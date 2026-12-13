"""Service rules with a fake `repo` module, a fake `ensure_row` and a fake
connection: no Postgres."""

import json

import pytest

from plumbline.core.errors import NotFound
from plumbline.features.feedback import service
from plumbline.features.feedback.repo import FeedbackRow
from plumbline.features.feedback.schemas import FeedbackRequest

CITE = {
    "document_id": "doc_1",
    "title": "Handbook",
    "filename": "employee-handbook.docx",
    "locator": "p. 2",
}


class FakeRepo:
    def __init__(self, **returns):
        self.returns = returns
        self.calls = []

    def __getattr__(self, name):
        def call(conn, *args):
            self.calls.append((name, *args))
            return self.returns.get(name)

        return call


class FakeConn:
    """Records every transaction() entry and exit."""

    def __init__(self):
        self.events = []

    def transaction(self):
        return self

    def __enter__(self):
        self.events.append("enter")

    def __exit__(self, exc_type, exc, tb):
        self.events.append("exit")


@pytest.fixture
def use(monkeypatch):
    def _use(**returns):
        fake = FakeRepo(**returns)
        monkeypatch.setattr(service, "repo", fake)
        return fake

    return _use


@pytest.fixture
def ensured(monkeypatch):
    calls = []
    monkeypatch.setattr(
        service.unanswered_service, "ensure_row", lambda conn, pid: calls.append(pid)
    )
    return calls


def _record(conn, result, **kw):
    return service.record_answer(
        conn, "Q?", result, chat_model="m", embedding_model="e", threshold=0.3, **kw
    )


def test_record_answer_opens_no_transaction_and_returns_an_ans_id(use, ensured):
    fake = use()
    conn = FakeConn()

    answer_id = _record(
        conn, {"answer": "a", "abstained": False, "citations": []}, conversation_id=5
    )

    assert answer_id.startswith("ans_")
    assert conn.events == []
    (call,) = fake.calls
    assert call[:2] == ("insert_answer", answer_id)
    assert call[2:] == ("Q?", "a", False, "[]", "m", "e", 0.3, 5, None)


def test_record_answer_copies_citation_keys_and_serialises_scope(use, ensured):
    fake = use()
    scope = [{"id": "col_1", "name": "HR"}]
    cite = {**CITE, "id": "c1", "text": "the passage", "score": 0.9}

    _record(
        FakeConn(),
        {"answer": "a", "abstained": False, "citations": [cite]},
        scope=scope,
    )

    (call,) = fake.calls
    assert json.loads(call[5]) == [{**CITE, "id": "c1", "text": "the passage"}]
    assert call[-1] == json.dumps(scope)


def test_record_answer_calls_ensure_row_only_for_an_abstention(use, ensured):
    use()
    _record(FakeConn(), {"answer": "a", "abstained": False, "citations": []})
    assert ensured == []

    answer_id = _record(
        FakeConn(), {"answer": "no", "abstained": True, "citations": []}
    )

    assert ensured == [answer_id]


def test_save_feedback_runs_in_one_transaction(use, ensured):
    fake = use(upsert_feedback=1)
    conn = FakeConn()
    req = FeedbackRequest(answer_id="ans_1", rating="down", reason="wrong", comment="c")

    assert service.save_feedback(conn, req) is None

    assert fake.calls == [("upsert_feedback", "ans_1", "down", "wrong", "c")]
    assert conn.events == ["enter", "exit"]
    assert ensured == ["ans_1"]


def test_save_feedback_ensures_no_row_for_a_thumbs_up(use, ensured):
    use(upsert_feedback=1)

    service.save_feedback(FakeConn(), FeedbackRequest(answer_id="ans_1", rating="up"))

    assert ensured == []


def test_save_feedback_raises_not_found_when_no_row_is_written(use, ensured):
    use(upsert_feedback=0)

    with pytest.raises(NotFound, match="^Answer not found$"):
        service.save_feedback(
            FakeConn(), FeedbackRequest(answer_id="ans_nope", rating="down")
        )

    assert ensured == []


def _row(rating, reason=None, abstained=False, citations=(CITE,)):
    return FeedbackRow(
        "ans_1", "Q?", "A", abstained, list(citations), "m", "e", 0.3,
        rating, reason, "c",
    )  # fmt: skip


@pytest.mark.parametrize(
    "row, answerable, stems",
    [
        (_row("up"), True, [("employee-handbook", "p. 2")]),
        (_row("up", abstained=True, citations=()), False, []),
        (_row("down", "should_have_answered"), True, []),
        (_row("down", "wrong_source"), None, [("employee-handbook", "p. 2")]),
        (_row("down"), None, [("employee-handbook", "p. 2")]),
    ],
)
def test_export_maps_answerable_and_supporting(use, row, answerable, stems):
    use(list_feedback_rows=[row])

    (item,) = service.export_candidates(None)

    assert item["id"] == "fb-ans_1"
    assert item["answerable"] is answerable
    assert [(s["document"], s["locator"]) for s in item["supporting"]] == stems
    assert item["reference_answer"] == "" and item["key_fact"] == ""
    assert item["feedback"] == {
        "rating": row.rating,
        "reason": row.reason,
        "comment": "c",
        "answer": "A",
        "chat_model": "m",
        "embedding_model": "e",
        "abstain_threshold": 0.3,
    }
