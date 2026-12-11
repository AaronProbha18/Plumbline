"""POST /data/delete-everything against a real database (#191)."""

import threading
import time

import psycopg
import pytest
from fastapi.testclient import TestClient

from plumbline.api.app import app
from plumbline.api.deps import get_conn
from plumbline.features.conversations import service as conversations_service
from plumbline.features.data import repo
from plumbline.features.feedback.schemas import FeedbackRequest
from plumbline.features.feedback.service import save_feedback

pytestmark = pytest.mark.db

PHRASE = "delete everything"
ANSWER = {"answer": "No.", "abstained": True, "citations": []}
TABLES = [
    "conversations",
    "answers",
    "feedback",
    "unanswered_questions",
    "jobs",
    "documents",
    "chunks",
    "collections",
    "document_collections",
    "starter_questions",
    "starter_question_runs",
]


@pytest.fixture
def db(migrate, database_url):
    migrate()
    with psycopg.connect(database_url, autocommit=True) as c:
        yield c


@pytest.fixture
def client(db, database_url):
    def conn():
        with psycopg.connect(database_url, autocommit=True) as c:
            yield c

    app.dependency_overrides[get_conn] = conn
    yield TestClient(app, raise_server_exceptions=False)
    app.dependency_overrides.clear()


def _seed(db):
    """One of everything: history (the abstained answer also makes an unanswered
    question), finished and queued jobs, a document with all it owns."""
    answer_id, _ = conversations_service.record_turn(
        db, "Refund window?", ANSWER, threshold=0.3, chat_model="m", embedding_model="e"
    )
    save_feedback(db, FeedbackRequest(answer_id=answer_id, rating="down"))
    for public_id, kind, state in [
        ("job_ok", "recheck_all", "succeeded"),
        ("job_bad", "starter_questions", "failed"),
        ("job_queued", "recheck_all", "queued"),
    ]:
        db.execute(
            "INSERT INTO jobs (public_id, kind, state, payload)"
            " VALUES (%s, %s, %s, '{}')",
            (public_id, kind, state),
        )
    (doc,) = db.execute(
        "INSERT INTO documents (public_id, content_hash, title, filename, connector)"
        " VALUES ('doc_1', repeat('a', 64), 'Doc 1', 'd.pdf', 'pdf') RETURNING id"
    ).fetchone()
    (chunk,) = db.execute(
        "INSERT INTO chunks (document_id, ordinal, text, locator, embedding)"
        " VALUES (%s, 0, 'Passage.', 'p. 1', '[1,0,0,0,0,0,0,0]') RETURNING id",
        (doc,),
    ).fetchone()
    db.execute("INSERT INTO collections (public_id, name) VALUES ('col_1', 'Policies')")
    db.execute(
        "INSERT INTO document_collections (document_id, collection_id)"
        " SELECT %s, id FROM collections",
        (doc,),
    )
    db.execute(
        "INSERT INTO starter_questions (document_id, chunk_id, question)"
        " VALUES (%s, %s, 'What is in the passage?')",
        (doc, chunk),
    )
    db.execute("INSERT INTO starter_question_runs (document_id) VALUES (%s)", (doc,))


def _counts(db):
    return {t: db.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in TABLES}


def _delete(client, **body):
    return client.post("/data/delete-everything", json={"confirm": PHRASE, **body})


def test_history_is_deleted_and_documents_are_kept(client, db):
    _seed(db)

    response = _delete(client)

    assert response.status_code == 200
    assert response.json() == {
        "conversations": 1,
        "answers": 1,
        "feedback": 1,
        "unanswered_questions": 1,
        "jobs": 2,
        "documents": 0,
    }
    assert _counts(db) == {
        "conversations": 0,
        "answers": 0,
        "feedback": 0,
        "unanswered_questions": 0,
        "jobs": 1,  # the queued one
        "documents": 1,
        "chunks": 1,
        "collections": 1,
        "document_collections": 1,
        "starter_questions": 1,
        "starter_question_runs": 1,
    }


def test_include_documents_also_deletes_what_they_own_and_keeps_collections(client, db):
    _seed(db)

    response = _delete(client, include_documents=True)

    assert response.status_code == 200
    assert response.json()["documents"] == 1
    assert _counts(db) == {
        "conversations": 0,
        "answers": 0,
        "feedback": 0,
        "unanswered_questions": 0,
        "jobs": 1,
        "documents": 0,
        "chunks": 0,
        "collections": 1,  # kept, empty
        "document_collections": 0,
        "starter_questions": 0,
        "starter_question_runs": 0,
    }


def test_an_empty_database_deletes_nothing_and_says_so(client):
    assert _delete(client, include_documents=True).json() == dict.fromkeys(
        [
            "conversations",
            "answers",
            "feedback",
            "unanswered_questions",
            "jobs",
            "documents",
        ],
        0,
    )


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"include_documents": True},
        {"confirm": ""},
        {"confirm": "Delete everything"},
        {"confirm": " delete everything"},
        {"confirm": "delete everything "},
        {"confirm": "delete"},
        {"confirm": None},
        {"confirm": True},
    ],
    ids=[
        "no-confirm",
        "only-include",
        "empty",
        "capitalised",
        "leading-space",
        "trailing-space",
        "partial",
        "null",
        "boolean",
    ],
)
def test_a_missing_or_different_confirm_is_422_and_deletes_nothing(client, db, body):
    _seed(db)
    before = _counts(db)

    response = client.post("/data/delete-everything", json=body)

    assert response.status_code == 422
    assert _counts(db) == before


def test_no_body_is_422_and_deletes_nothing(client, db):
    _seed(db)
    before = _counts(db)

    assert client.post("/data/delete-everything").status_code == 422
    assert _counts(db) == before


def test_a_failure_part_way_rolls_everything_back(client, db, monkeypatch):
    _seed(db)
    before = _counts(db)

    def fail(conn):
        raise RuntimeError("boom")

    monkeypatch.setattr(repo, "delete_documents", fail)
    response = _delete(client, include_documents=True)

    assert response.status_code == 500
    assert _counts(db) == before


def test_a_running_job_survives_and_finishes(client, db, job_runner, job_handlers):
    release = threading.Event()
    job_handlers["recheck_all"] = lambda conn, payload, progress: (
        release.wait(5) and {"ok": True}
    )
    job_id, _ = job_runner.submit("recheck_all", {})
    db.execute(
        "INSERT INTO jobs (public_id, kind, state, payload)"
        " VALUES ('job_done', 'starter_questions', 'succeeded', '{}')"
    )

    response = _delete(client)

    assert response.json()["jobs"] == 1  # job_done only
    assert job_runner.status(job_id)["state"] in ("queued", "running")
    # still active, so a new job of that kind is not created
    assert job_runner.submit("recheck_all", {}) == (job_id, False)

    release.set()
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        job = job_runner.status(job_id)
        if job["state"] == "succeeded":
            break
        time.sleep(0.02)
    assert job["state"] == "succeeded" and job["error"] is None


@pytest.mark.parametrize(
    "content_type", ["text/plain", "application/x-www-form-urlencoded", None]
)
def test_a_json_body_not_sent_as_json_is_422_and_deletes_nothing(
    client, db, content_type
):
    """A cross-site form or simple `fetch` can send text/plain with no preflight."""
    _seed(db)
    before = _counts(db)
    headers = {"Content-Type": content_type} if content_type else {}

    response = client.post(
        "/data/delete-everything",
        content=f'{{"confirm": "{PHRASE}", "include_documents": true}}',
        headers=headers,
    )

    assert response.status_code == 422
    assert _counts(db) == before


def test_a_cross_site_preflight_gets_no_allow_origin(client):
    """The app sends no CORS headers, so a browser blocks a cross-site call."""
    response = client.options(
        "/data/delete-everything",
        headers={
            "Origin": "https://example.invalid",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )

    assert not response.is_success
    assert not [h for h in response.headers if h.lower().startswith("access-control-")]
