import psycopg
import pytest
from fastapi.testclient import TestClient

from plumbline.api.app import app
from plumbline.api.deps import get_conn, get_llm, get_retriever
from plumbline.features.feedback.schemas import FeedbackRequest
from plumbline.features.feedback.service import record_answer, save_feedback

pytestmark = pytest.mark.db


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


def _add(db, question, *, abstained, rating=None, age_days=0):
    pid = record_answer(
        db,
        question,
        {"answer": "SECRET-ANSWER", "citations": [], "abstained": abstained},
        chat_model="m",
        embedding_model="e",
        threshold=0.3,
    )
    db.execute(
        "UPDATE answers SET created_at = now() - make_interval(days => %s)"
        " WHERE public_id = %s",
        (age_days, pid),
    )
    if rating:
        save_feedback(
            db, FeedbackRequest(answer_id=pid, rating=rating, reason="wrong_source")
        )


def test_shape_and_no_internals(client, db):
    _add(db, "Refused?", abstained=True)
    _add(db, "Wrong?", abstained=False, rating="down")

    r = client.get("/unanswered")

    assert r.status_code == 200
    items = r.json()["items"]
    assert len(items) == 2
    for item in items:
        assert set(item) == {
            "id",
            "question",
            "count",
            "last_asked_at",
            "reason",
            "feedback_reason",
            "dismissal_reason",
            "dismissed_at",
            "count_since_dismissed",
            "may_be_answered",
        }
        assert item["id"].startswith("uq_")
    for leak in ("score", "confidence", "ans_", "public_id", "SECRET-ANSWER"):
        assert leak not in r.text


def test_days_filters_the_range(client, db):
    _add(db, "Old?", abstained=True, age_days=40)

    assert client.get("/unanswered?days=30").json() == {
        "items": [],
        "counts": {"open": 0, "dismissed": 0},
    }
    assert len(client.get("/unanswered?days=90").json()["items"]) == 1
    assert len(client.get("/unanswered").json()["items"]) == 1


def test_dismissed_filter_and_default_count(client, db):
    _add(db, "Open?", abstained=True)
    _add(db, "Hidden?", abstained=True)
    db.execute(
        "UPDATE unanswered_questions SET dismissed_at = now() WHERE key = 'hidden?'"
    )

    default = client.get("/unanswered").json()["items"]
    shown = client.get("/unanswered?dismissed=false").json()["items"]
    hidden = client.get("/unanswered?dismissed=true").json()["items"]

    assert [i["question"] for i in default] == ["Open?"]
    assert shown == default
    assert [i["question"] for i in hidden] == ["Hidden?"]


def test_counts_are_the_same_for_both_tabs(client, db):
    _add(db, "Open?", abstained=True)
    _add(db, "Hidden?", abstained=True)
    db.execute(
        "UPDATE unanswered_questions SET dismissed_at = now() WHERE key = 'hidden?'"
    )
    want = {"open": 1, "dismissed": 1}
    assert client.get("/unanswered").json()["counts"] == want
    body = client.get("/unanswered?dismissed=true").json()
    assert body["counts"] == want
    (item,) = body["items"]
    assert item["dismissed_at"] is not None
    assert item["count_since_dismissed"] == 0


@pytest.mark.parametrize("days", ["5", "abc"])
def test_invalid_days_is_422(client, days):
    assert client.get(f"/unanswered?days={days}").status_code == 422


def test_days_5_names_the_allowed_values(client):
    r = client.get("/unanswered?days=5")

    assert (r.status_code, r.json()) == (422, {"detail": "days must be 7, 30 or 90"})


def _uid(db, key):
    return db.execute(
        "SELECT public_id FROM unanswered_questions WHERE key = %s", (key,)
    ).fetchone()[0]


def test_dismiss_hides_the_group(client, db):
    _add(db, "Refused?", abstained=True)

    r = client.post(f"/unanswered/{_uid(db, 'refused?')}/dismiss")

    assert r.status_code == 204
    assert client.get("/unanswered").json()["items"] == []
    assert len(client.get("/unanswered?dismissed=true").json()["items"]) == 1


def test_dismiss_marked_wrong_without_reason_is_422(client, db):
    _add(db, "Wrong?", abstained=False, rating="down")
    uid = _uid(db, "wrong?")

    assert client.post(f"/unanswered/{uid}/dismiss", json={}).status_code == 422
    assert (
        client.post(f"/unanswered/{uid}/dismiss", json={"reason": "bogus"}).status_code
        == 422
    )
    assert (
        client.post(f"/unanswered/{uid}/dismiss", json={"reason": "fixed"}).status_code
        == 204
    )
    assert len(client.get("/unanswered?dismissed=true").json()["items"]) == 1


def test_dismiss_unknown_id_is_404(client):
    r = client.post("/unanswered/uq_nope/dismiss")

    assert r.status_code == 404
    assert r.json() == {"detail": "Not found"}


def test_restore_returns_the_group_with_its_full_count(client, db):
    _add(db, "Refused?", abstained=True)
    uid = _uid(db, "refused?")
    client.post(f"/unanswered/{uid}/dismiss")
    _add(db, "refused?", abstained=True)

    assert client.post(f"/unanswered/{uid}/restore").status_code == 204

    (item,) = client.get("/unanswered").json()["items"]
    assert (item["id"], item["count"]) == (uid, 2)
    assert client.get("/unanswered?dismissed=true").json()["items"] == []


def test_restore_unknown_id_is_404(client):
    r = client.post("/unanswered/uq_nope/restore")

    assert r.status_code == 404
    assert r.json() == {"detail": "Not found"}


class _Graph:
    def __init__(self, result=None, fail=False):
        self.result, self.fail, self.questions = result, fail, []

    def __call__(self, retriever, llm, threshold):
        return self

    def invoke(self, state):
        self.questions.append(state["question"])
        if self.fail:
            raise RuntimeError("model down SECRET")
        return self.result


_REFUSED = {"answer": "no", "citations": [], "abstained": True}


def _cited(db):
    db.execute(
        "INSERT INTO documents (public_id, content_hash, title, filename, connector)"
        " VALUES ('doc_L', repeat('a', 64), 'Leave policy', 'f.pdf', 'pdf')"
    )
    cit = {"document_id": "doc_L", "title": "Leave policy", "locator": "p. 1"}
    return {"answer": "x", "citations": [cit], "abstained": False}


@pytest.fixture
def recheck(client, db, monkeypatch):
    app.dependency_overrides[get_retriever] = lambda: None
    app.dependency_overrides[get_llm] = lambda: None

    def run(graph, uid):
        monkeypatch.setattr("plumbline.features.unanswered.service.build_graph", graph)
        return client.post(f"/unanswered/{uid}/recheck")

    return run


def _tallies(db):
    return [
        db.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
        for t in ("answers", "conversations", "feedback")
    ]


def test_recheck_cited_answer_resolves_and_hides(client, db, recheck):
    _add(db, "Refused?", abstained=True)
    uid = _uid(db, "refused?")
    before = _tallies(db)
    graph = _Graph(_cited(db))

    r = recheck(graph, uid)

    assert r.status_code == 200
    assert r.json() == {"resolved": True, "document_title": "Leave policy"}
    assert graph.questions == ["Refused?"]
    assert _tallies(db) == before
    assert client.get("/unanswered").json()["counts"] == {"open": 0, "dismissed": 0}
    row = db.execute(
        "SELECT resolved_at IS NOT NULL, resolved_document_title,"
        " resolved_document_id = (SELECT id FROM documents),"
        " last_rechecked_at IS NOT NULL FROM unanswered_questions"
    ).fetchone()
    assert row == (True, "Leave policy", True, True)


def test_recheck_refusal_keeps_the_row_and_clears_the_mark(client, db, recheck):
    _add(db, "Refused?", abstained=True, age_days=1)
    db.execute(
        "INSERT INTO documents (public_id, content_hash, title, filename, connector)"
        " VALUES ('doc_L', repeat('a', 64), 't', 'f.pdf', 'pdf')"
    )
    uid = _uid(db, "refused?")
    assert client.get("/unanswered").json()["items"][0]["may_be_answered"] is True
    before = _tallies(db)

    r = recheck(_Graph(_REFUSED), uid)

    assert r.json() == {"resolved": False}
    assert _tallies(db) == before
    (item,) = client.get("/unanswered").json()["items"]
    assert (item["count"], item["may_be_answered"]) == (1, False)
    assert (
        db.execute("SELECT resolved_at FROM unanswered_questions").fetchone()[0] is None
    )


def test_recheck_unknown_or_dismissed_is_404(client, db, recheck):
    _add(db, "Refused?", abstained=True)
    uid = _uid(db, "refused?")
    client.post(f"/unanswered/{uid}/dismiss")
    graph = _Graph(_REFUSED)

    assert recheck(graph, "uq_nope").status_code == 404
    r = recheck(graph, uid)

    assert (r.status_code, r.json()) == (404, {"detail": "Not found"})
    assert graph.questions == []


def test_recheck_pipeline_failure_is_503_and_writes_nothing(client, db, recheck):
    _add(db, "Refused?", abstained=True)
    uid = _uid(db, "refused?")
    before = _tallies(db)

    r = recheck(_Graph(fail=True), uid)

    assert (r.status_code, r.json()) == (503, {"detail": "Re-check failed"})
    assert "SECRET" not in r.text
    assert _tallies(db) == before
    row = db.execute(
        "SELECT resolved_at, last_rechecked_at FROM unanswered_questions"
    ).fetchone()
    assert row == (None, None)
