"""Every JSON route sends exactly the bytes the service's dict renders to (#109).

Before response models, a route annotated `-> dict` (or `list[dict]`) returned the
service's dict and FastAPI serialized it with Pydantic, so `render` does the same.
Each case compares it with the response `content`: same keys, same order, same
number types (`1` stays `1`), same timestamp text (every timestamp is written with
`Z`), same `null`s and absent keys. A response model drops a key it does not declare without a word, so
this is the test that notices. Each case covers one shape variant of a route.

Exempt, no JSON body: the 8 routes that return 204 and the SSE `POST /chat`.
"""

import json
import threading
import time
from pathlib import Path

import psycopg
import pytest
from fake_connectors import GoodConnector
from fake_embeddings import FakeEmbeddings
from fastapi.testclient import TestClient
from pydantic_core import to_json

from plumbline.api.app import app
from plumbline.api.deps import (
    get_conn,
    get_connectors,
    get_embeddings,
    get_job_runner,
    get_llm,
    get_retriever,
)
from plumbline.features.collections import service as collections_service
from plumbline.features.conversations import service as conversations_service
from plumbline.features.documents import service as documents_service
from plumbline.features.feedback.schemas import FeedbackRequest
from plumbline.features.feedback.service import record_answer, save_feedback
from plumbline.features.jobs import service as jobs_service
from plumbline.features.quality import service as quality_service
from plumbline.features.starter_questions import service as starter_questions_service
from plumbline.features.unanswered import service as unanswered_service
from plumbline.infra import model_status

needs_db = pytest.mark.db

QUALITY_FIXTURES = Path(__file__).parent / "fixtures" / "quality"


def render(data) -> bytes:
    """The bytes FastAPI sent for a returned dict before #109.

    Those routes are annotated `-> dict`, which makes FastAPI validate the value and
    write it with Pydantic's JSON serializer. (An unannotated route would use
    `jsonable_encoder` instead, which writes a UTC datetime as `+00:00`, not `Z`.)
    """
    return to_json(data)


@pytest.fixture
def spy(monkeypatch):
    """`spy(module, name)` records what that service function returned to its route."""

    def watch(module, name):
        real, returned = getattr(module, name), []

        def wrapper(*args, **kwargs):
            returned.append(real(*args, **kwargs))
            return returned[-1]

        monkeypatch.setattr(module, name, wrapper)
        return returned

    return watch


def check(client, method, url, returned, status=200, shape=None, **kwargs):
    """Send one request; its body must be `render` of what the service returned."""
    returned.clear()
    response = client.request(method, url, **kwargs)
    assert response.status_code == status
    assert response.headers["content-type"] == "application/json"
    assert len(returned) == 1  # the route called the service exactly once
    data = returned[0] if shape is None else shape(returned[0])
    assert response.content == render(data)
    return response


@pytest.fixture
def plain(monkeypatch):
    """A client for routes that need no database."""
    monkeypatch.setenv("PLUMBLINE_LLM", "fake:chat")
    monkeypatch.setenv("PLUMBLINE_EMBEDDINGS", "fake:embed")
    monkeypatch.setenv("PLUMBLINE_ABSTAIN_THRESHOLD", "0.3")
    return TestClient(app)


@pytest.fixture
def db(migrate, database_url):
    migrate()
    with psycopg.connect(database_url, autocommit=True) as c:
        yield c


@pytest.fixture
def client(db, database_url, job_runner, job_handlers):
    job_handlers["starter_questions"] = (
        lambda conn, payload, progress: {}
    )  # uploads submit it

    def conn():
        with psycopg.connect(database_url, autocommit=True) as c:
            yield c

    app.dependency_overrides[get_conn] = conn
    app.dependency_overrides[get_embeddings] = FakeEmbeddings
    app.dependency_overrides[get_connectors] = lambda: {"good": GoodConnector()}
    app.dependency_overrides[get_job_runner] = lambda: job_runner
    yield TestClient(app, raise_server_exceptions=False)
    app.dependency_overrides.clear()


def _upload(client, name, data, **form):
    return client.post("/documents", files={"file": (name, data)}, data=form)


def _document(db, public_id="doc_L", title="Leave policy"):
    db.execute(
        "INSERT INTO documents (public_id, content_hash, title, filename, connector)"
        " VALUES (%s, md5(%s) || md5(%s), %s, 'f.pdf', 'pdf')",
        (public_id, public_id, public_id, title),
    )


# collections


@needs_db
def test_collections(client, spy):
    listed = spy(collections_service, "list_all")
    created = spy(collections_service, "create")
    renamed = spy(collections_service, "rename")

    empty = check(client, "GET", "/collections", listed)
    doc = _upload(client, "a.txt", b"alpha").json()
    made = check(client, "POST", "/collections", created, 201, json={"name": "Café"})
    col = made.json()["id"]
    client.post("/collections", json={"name": "Empty one"})
    client.put(f"/collections/{col}/documents/{doc['document_id']}")
    full = check(client, "GET", "/collections", listed)
    rename = check(
        client, "PATCH", f"/collections/{col}", renamed, json={"name": "Café 2"}
    )

    assert empty.content == b"[]"
    assert "Café".encode() in made.content  # not escaped to \u00e9
    assert sorted(c["document_count"] for c in full.json()) == [0, 1]
    assert rename.json()["document_count"] == 1


# conversations


def _turn(db, question, result, conversation_id=None, scope=None):
    return conversations_service.record_turn(
        db,
        question,
        result,
        threshold=0.3,
        chat_model="m",
        embedding_model="e",
        conversation_id=conversation_id,
        scope=scope,
    )


def _citation(document_id):
    return {
        "id": "c1",
        "text": f"Passage of {document_id}",
        "document_id": document_id,
        "title": f"Title of {document_id}",
        "filename": "f.pdf",
        "locator": "p. 1",
    }


@needs_db
def test_conversations(client, db, spy):
    listed = spy(conversations_service, "list_all")
    got = spy(conversations_service, "get")
    renamed = spy(conversations_service, "rename")
    _document(db, "doc_here")
    scope = [{"id": "col_1", "name": "Café"}]
    cited = {
        "answer": "Yes [c1][c2]",
        "abstained": False,
        "citations": [_citation("doc_here"), _citation("doc_gone")],  # one deleted
    }
    refused = {"answer": "No", "abstained": True, "citations": []}
    # A title past 80 characters is cut with "…".
    _, plain_conv = _turn(db, "Café " + "x" * 90, cited)
    _turn(db, "And now?", refused, conversation_id=plain_conv)
    _, scoped_conv = _turn(db, "Scoped?", cited, scope=scope)

    check(client, "GET", "/conversations", listed)
    unscoped = check(client, "GET", f"/conversations/{plain_conv}", got)
    scoped = check(client, "GET", f"/conversations/{scoped_conv}", got)
    check(
        client, "PATCH", f"/conversations/{plain_conv}", renamed, json={"title": "Café"}
    )

    assert unscoped.json()["scope"] is None
    assert unscoped.json()["turns"][1]["citations"] == []
    assert scoped.json()["scope"] == scope
    assert [c["indexed"] for c in scoped.json()["turns"][0]["citations"]] == [
        True,
        False,
    ]


# documents


@needs_db
def test_documents_upload_and_list(client, spy):
    uploaded = spy(documents_service, "upload")
    listed = spy(documents_service, "list_documents")

    empty = check(client, "GET", "/documents", listed)
    col = client.post("/collections", json={"name": "Café"}).json()["id"]
    created = check(
        client,
        "POST",
        "/documents",
        uploaded,
        201,
        files={"file": ("a.txt", b"alpha")},
        data={"collection_id": col},
    )
    duplicate = check(
        client, "POST", "/documents", uploaded, 200, files={"file": ("b.txt", b"alpha")}
    )
    check(
        client, "POST", "/documents", uploaded, 201, files={"file": ("c.txt", b"beta")}
    )
    listing = check(client, "GET", "/documents", listed)

    assert empty.content == b"[]"
    assert (created.json()["created"], duplicate.json()["created"]) == (True, False)
    assert sorted(len(d["collections"]) for d in listing.json()) == [0, 1]


@needs_db
def test_documents_samples_indexed_and_failed(client, spy, tmp_path, monkeypatch):
    samples = spy(documents_service, "index_samples")
    (tmp_path / "one.txt").write_bytes(b"one")
    (tmp_path / "two.txt").write_bytes(b"two")
    (tmp_path / "bad.txt").write_bytes(b"\xff\xfe")  # not UTF-8: a ParseError
    (tmp_path / "photo.png").write_bytes(b"\x89PNG")  # no connector
    monkeypatch.setenv("PLUMBLINE_SAMPLES_DIR", str(tmp_path))

    first = check(client, "POST", "/documents/samples", samples)
    again = check(client, "POST", "/documents/samples", samples)

    body = first.json()
    assert [i["filename"] for i in body["indexed"]] == ["one.txt", "two.txt"]
    assert [f["filename"] for f in body["failed"]] == ["bad.txt", "photo.png"]
    assert all(i["created"] for i in body["indexed"])
    assert not any(i["created"] for i in again.json()["indexed"])


# unanswered


def _answer(db, question, *, abstained, rating=None):
    pid = record_answer(
        db,
        question,
        {"answer": "x", "citations": [], "abstained": abstained},
        chat_model="m",
        embedding_model="e",
        threshold=0.3,
    )
    if rating:
        save_feedback(
            db, FeedbackRequest(answer_id=pid, rating=rating, reason="wrong_source")
        )


def _uid(db, key):
    return db.execute(
        "SELECT public_id FROM unanswered_questions WHERE key = %s", (key,)
    ).fetchone()[0]


@needs_db
def test_unanswered_list_empty(client, spy):
    listed = spy(unanswered_service, "list_groups")

    empty = check(client, "GET", "/unanswered", listed)

    assert empty.json() == {"items": [], "counts": {"open": 0, "dismissed": 0}}


@needs_db
def test_unanswered_list_open_and_dismissed_groups(client, db, spy):
    listed = spy(unanswered_service, "list_groups")
    _answer(db, "Early refusal?", abstained=True)
    _document(db)  # newer than the first group only, so it may be answered now
    _answer(db, "Late refusal Café?", abstained=True)
    _answer(db, "Marked wrong?", abstained=False, rating="down")
    _answer(db, "Hidden with reason?", abstained=True)
    _answer(db, "Hidden without?", abstained=True)
    client.post(
        f"/unanswered/{_uid(db, 'hidden with reason?')}/dismiss",
        json={"reason": "fixed", "note": "n"},
    )
    client.post(f"/unanswered/{_uid(db, 'hidden without?')}/dismiss")
    _answer(db, "hidden without?", abstained=True)  # asked again after dismissal

    default = check(client, "GET", "/unanswered", listed)
    dismissed = check(client, "GET", "/unanswered?dismissed=true", listed)
    ranged = check(client, "GET", "/unanswered?days=7&dismissed=false", listed)

    items = default.json()["items"]
    assert {i["reason"] for i in items} == {"not_in_documents", "marked_wrong"}
    assert {i["feedback_reason"] for i in items} == {None, "wrong_source"}
    assert {i["may_be_answered"] for i in items} == {True, False}
    hidden = dismissed.json()["items"]
    assert {i["dismissal_reason"] for i in hidden} == {None, "fixed"}
    assert {i["count_since_dismissed"] for i in hidden} == {0, 1}
    assert ranged.json() == default.json()


class _Graph:
    def __init__(self, result):
        self.result = result

    def __call__(self, retriever, llm, threshold):
        return self

    def invoke(self, state):
        return self.result


@needs_db
@pytest.mark.parametrize(
    ("result", "resolved"),
    [
        (
            {
                "answer": "x",
                "abstained": False,
                "citations": [{"document_id": "doc_L", "title": "Leave policy"}],
            },
            True,
        ),
        ({"answer": "no", "abstained": True, "citations": []}, False),
    ],
    ids=["resolved", "still_open"],
)
def test_unanswered_recheck(client, db, spy, monkeypatch, result, resolved):
    rechecked = spy(unanswered_service, "recheck")
    app.dependency_overrides[get_retriever] = lambda: None
    app.dependency_overrides[get_llm] = lambda: None
    monkeypatch.setattr(unanswered_service, "build_graph", _Graph(result))
    _document(db)
    _answer(db, "Refused?", abstained=True)

    r = check(client, "POST", f"/unanswered/{_uid(db, 'refused?')}/recheck", rechecked)

    assert r.json()["resolved"] is resolved
    assert ("document_title" in r.json()) is resolved


@needs_db
def test_unanswered_recheck_all_new_then_existing(
    client, db, spy, job_runner, job_handlers
):
    started = spy(unanswered_service, "start_recheck_all")
    release = threading.Event()
    job_handlers["recheck_all"] = lambda conn, payload, progress: release.wait(5) and {}
    _answer(db, "Refused?", abstained=True)

    def job_id(pair):
        return {"job_id": pair[0]}

    new = check(
        client, "POST", "/unanswered/recheck-all", started, 202, job_id, json={}
    )
    existing = check(
        client,
        "POST",
        "/unanswered/recheck-all",
        started,
        200,
        job_id,
        json={"days": 7},
    )
    release.set()
    _finished(job_runner, new.json()["job_id"])

    assert new.json()["job_id"].startswith("job_")
    assert existing.json() == new.json()


@needs_db
def test_documents_re_embed_new_then_existing(
    client, db, spy, job_runner, job_handlers, monkeypatch
):
    monkeypatch.setenv("PLUMBLINE_EMBEDDINGS", "model-b")
    started = spy(documents_service, "start_re_embed")
    release = threading.Event()
    job_handlers["re_embed"] = lambda conn, payload, progress: release.wait(5) and {}

    def job_id(pair):
        return {"job_id": pair[0]}

    new = check(client, "POST", "/documents/re-embed", started, 202, job_id)
    existing = check(client, "POST", "/documents/re-embed", started, 200, job_id)
    release.set()
    _finished(job_runner, new.json()["job_id"])

    assert new.json()["job_id"].startswith("job_")
    assert existing.json() == new.json()


# starter questions


def _starter_question(db, public_id, title, question):
    _document(db, public_id, title)
    doc = db.execute(
        "SELECT id FROM documents WHERE public_id = %s", (public_id,)
    ).fetchone()[0]
    chunk = db.execute(
        "INSERT INTO chunks (document_id, ordinal, text, locator, embedding)"
        " VALUES (%s, 0, 't', 'p. 1', %s::vector) RETURNING id",
        (doc, str([1.0] + [0.0] * 7)),
    ).fetchone()[0]
    db.execute(
        "INSERT INTO starter_questions (document_id, chunk_id, question)"
        " VALUES (%s, %s, %s)",
        (doc, chunk, question),
    )


@needs_db
def test_starter_questions_empty(client, spy):
    listed = spy(starter_questions_service, "list_questions")

    empty = check(client, "GET", "/starter-questions", listed)

    assert empty.content == b'{"questions":[]}'


@needs_db
def test_starter_questions_all_documents_and_a_collection(client, db, spy):
    listed = spy(starter_questions_service, "list_questions")
    _starter_question(db, "doc_A", "Leave policy", "How much leave is there?")
    _starter_question(db, "doc_B", "Café menu", "What is on the café menu?")
    col = client.post("/collections", json={"name": "Café"}).json()["id"]
    client.put(f"/collections/{col}/documents/doc_B")

    everything = check(client, "GET", "/starter-questions", listed)
    scoped = check(client, "GET", "/starter-questions", listed, params={"scope": col})
    unknown = check(
        client, "GET", "/starter-questions", listed, params={"scope": "col_nope"}
    )

    assert [q["document_id"] for q in everything.json()["questions"]] == [
        "doc_B",
        "doc_A",
    ]
    assert scoped.json()["questions"] == [
        {
            "question": "What is on the café menu?",
            "document_id": "doc_B",
            "document_title": "Café menu",
        }
    ]
    assert unknown.content == b'{"questions":[]}'


# jobs


def _finished(job_runner, job_id):
    deadline = time.monotonic() + 5
    while job_runner.status(job_id)["state"] in ("queued", "running"):
        assert time.monotonic() < deadline
        time.sleep(0.02)


@needs_db
def test_job_queued(client, db, spy):
    status = spy(jobs_service, "status")
    db.execute(
        "INSERT INTO jobs (public_id, kind, payload) VALUES ('job_q', 'recheck_all', '{}')"
    )

    r = check(client, "GET", "/jobs/job_q", status)

    assert (r.json()["state"], r.json()["started_at"]) == ("queued", None)


@needs_db
def test_job_running_then_succeeded(client, job_runner, job_handlers, spy):
    status = spy(jobs_service, "status")
    release, reported = threading.Event(), threading.Event()

    def handler(conn, payload, progress):
        progress(2, 5)
        reported.set()
        release.wait(5)
        return {"resolved": 1, "still": 0, "failed": ["uq_x"]}

    job_handlers["recheck_all"] = handler
    job_id, _ = job_runner.submit("recheck_all", {"ids": []})
    assert reported.wait(5)

    running = check(client, "GET", f"/jobs/{job_id}", status)
    release.set()
    _finished(job_runner, job_id)
    done = check(client, "GET", f"/jobs/{job_id}", status)

    assert (running.json()["state"], running.json()["result"]) == ("running", None)
    assert done.json()["state"] == "succeeded"
    assert done.json()["result"] == {"resolved": 1, "still": 0, "failed": ["uq_x"]}


@needs_db
def test_job_failed(client, job_runner, job_handlers, spy):
    status = spy(jobs_service, "status")

    def handler(conn, payload, progress):
        raise RuntimeError("boom")

    job_handlers["recheck_all"] = handler
    job_id, _ = job_runner.submit("recheck_all", {})
    _finished(job_runner, job_id)

    r = check(client, "GET", f"/jobs/{job_id}", status)

    assert (r.json()["state"], r.json()["error"]) == ("failed", "job failed")
    assert r.json()["result"] is None


# quality


@pytest.mark.parametrize(
    ("name", "state"),
    [
        ("nope", "not_measured"),
        ("sampled", "not_measured"),
        ("both_pass", "measured"),
        ("docx_fails_faithfulness", "measured"),
        ("with_counts", "measured"),
    ],
)
def test_quality_from_fixture(plain, spy, monkeypatch, name, state):
    loaded = spy(quality_service, "load_quality")
    monkeypatch.setenv("PLUMBLINE_EVAL_SUMMARY", str(QUALITY_FIXTURES / f"{name}.json"))

    r = check(plain, "GET", "/quality", loaded)

    assert r.json()["state"] == state


def test_quality_ignores_per_question(plain, monkeypatch):
    bodies = []
    for name in ("with_counts", "with_per_question"):
        monkeypatch.setenv(
            "PLUMBLINE_EVAL_SUMMARY", str(QUALITY_FIXTURES / f"{name}.json")
        )
        bodies.append(plain.get("/quality").content)

    assert bodies[0] == bodies[1] and b"per_question" not in bodies[1]


def test_quality_not_measured_is_exactly_two_keys(plain, monkeypatch):
    monkeypatch.setenv("PLUMBLINE_EVAL_SUMMARY", str(QUALITY_FIXTURES / "nope.json"))

    assert plain.get("/quality").content == (
        b'{"state":"not_measured","eval_command":"uv run plumbline-eval"}'
    )


def test_quality_measured_with_other_models_lists_the_differences(
    plain, spy, monkeypatch
):
    loaded = spy(quality_service, "load_quality")
    monkeypatch.setenv(
        "PLUMBLINE_EVAL_SUMMARY", str(QUALITY_FIXTURES / "both_pass.json")
    )
    monkeypatch.setenv("PLUMBLINE_LLM", "other:chat")
    monkeypatch.setenv("PLUMBLINE_EMBEDDINGS", "other:embed")
    monkeypatch.setenv("PLUMBLINE_ABSTAIN_THRESHOLD", "0.5")

    r = check(plain, "GET", "/quality", loaded)

    assert r.json()["config_matches"] is False
    assert r.json()["config_differences"] == ["chat", "embeddings", "threshold"]


def test_quality_whole_numbers_stay_ints(plain, spy, monkeypatch, tmp_path):
    loaded = spy(quality_service, "load_quality")
    summary = json.loads((QUALITY_FIXTURES / "both_pass.json").read_text("utf-8"))
    summary["threshold"] = 1
    for connector in summary["connectors"].values():
        connector["metrics"] = {"correctness": 1, "faithfulness": 0.5, "abstention": 0}
    path = tmp_path / "ints.json"
    path.write_text(json.dumps(summary), encoding="utf-8")
    monkeypatch.setenv("PLUMBLINE_EVAL_SUMMARY", str(path))
    monkeypatch.setenv("PLUMBLINE_ABSTAIN_THRESHOLD", "1")

    r = check(plain, "GET", "/quality", loaded)

    assert b'"threshold":1,' in r.content
    assert b'"metrics":{"correctness":1,"faithfulness":0.5,"abstention":0}' in r.content


@pytest.mark.parametrize("builtin", [True, False])
def test_connectors(plain, spy, builtin):
    listed = spy(quality_service, "list_connectors")
    if not builtin:
        app.dependency_overrides[get_connectors] = lambda: {"good": GoodConnector()}
    try:
        r = check(plain, "GET", "/connectors", listed)
    finally:
        app.dependency_overrides.clear()

    assert {c["builtin"] for c in r.json()} == {builtin}


# system


@pytest.mark.parametrize("llm", ["fake:chat", None])
def test_health(plain, monkeypatch, llm):
    if llm is None:
        monkeypatch.delenv("PLUMBLINE_LLM")

    r = plain.get("/health")

    assert r.headers["content-type"] == "application/json"
    assert r.content == render({"status": "ok", "chat_model": llm})
    assert r.content == (
        b'{"status":"ok","chat_model":"fake:chat"}'
        if llm
        else b'{"status":"ok","chat_model":null}'
    )


@pytest.mark.parametrize(
    ("checked", "literal"),
    [
        (("active", None), b'{"status":"active","reason":null}'),
        (
            ("unavailable", model_status.UNREACHABLE),
            b'{"status":"unavailable","reason":"Model server not reachable"}',
        ),
    ],
    ids=["available", "unavailable"],
)
def test_model_status(plain, spy, monkeypatch, checked, literal):
    chat_status = spy(model_status, "chat_status")
    monkeypatch.setattr(model_status, "_cached", None)  # restored after the test
    monkeypatch.setattr(model_status, "check_chat_model", lambda settings: checked)

    r = check(plain, "GET", "/models/chat/status?refresh=true", chat_status)

    assert r.content == literal


@needs_db
def test_embedding_status(client, db, spy, monkeypatch):
    status = spy(documents_service, "embedding_status")
    monkeypatch.setenv("PLUMBLINE_EMBEDDINGS", "fake:b")
    for i, model in enumerate(["fake:a", None, None]):
        _document(db, f"doc_{i}", f"T{i}")
        db.execute(
            "UPDATE documents SET embedding_model = %s WHERE public_id = %s",
            (model, f"doc_{i}"),
        )

    r = check(client, "GET", "/models/embeddings/status", status)

    assert r.content == (
        b'{"status":"mismatch","configured":"fake:b","indexed":["fake:a"],"unrecorded":2,'
        b'"pending_documents":3,"re_embed_job_id":null}'
    )
