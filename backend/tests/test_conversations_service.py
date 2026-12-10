"""Service rules with a fake `repo` module: no Postgres."""

from datetime import UTC, datetime

import pytest

from plumbline.api.deps import get_recorder
from plumbline.core.errors import InvalidInput, NotFound
from plumbline.core.settings import Settings
from plumbline.features.conversations import service
from plumbline.features.conversations.repo import (
    ConversationRow,
    ConversationSummary,
    TurnRow,
)

WHEN = datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC)


class FakeRepo:
    def __init__(self, **returns):
        self.returns = returns
        self.calls = []

    def __getattr__(self, name):
        def call(conn, *args):
            self.calls.append((name, *args))
            return self.returns.get(name)

        return call


@pytest.fixture
def use(monkeypatch):
    def _use(**returns):
        fake = FakeRepo(**returns)
        monkeypatch.setattr(service, "repo", fake)
        return fake

    return _use


def test_invalid_title_is_a_422_error_like_the_old_one():
    assert issubclass(service.InvalidTitle, InvalidInput)
    assert issubclass(service.InvalidTitle, ValueError)


@pytest.mark.parametrize("title", ["", "   ", "x" * 201])
def test_invalid_title_never_reaches_the_repo(use, title):
    fake = use()

    with pytest.raises(service.InvalidTitle, match="title must be 1-200 characters"):
        service.rename(None, "conv_a", title)

    assert fake.calls == []


def test_rename_strips_and_accepts_200_characters(use):
    fake = use(update_title=ConversationSummary("conv_a", "x", WHEN))

    service.rename(None, "conv_a", "  " + "x" * 200 + " ")

    assert fake.calls == [("update_title", "conv_a", "x" * 200)]


def test_rename_returns_public_dict_and_unknown_is_not_found(use):
    use(update_title=ConversationSummary("conv_a", "New", WHEN))
    assert service.rename(None, "conv_a", "New") == {
        "conversation_id": "conv_a",
        "title": "New",
        "updated_at": WHEN,
    }

    use(update_title=None)
    with pytest.raises(NotFound, match="^Conversation not found$"):
        service.rename(None, "conv_x", "New")


def test_title_from_question_collapses_whitespace_and_cuts_at_80():
    assert (
        service._title_from_question("  What  is\nthe refund window? ")
        == "What is the refund window?"
    )
    assert service._title_from_question("x" * 80) == "x" * 80
    assert service._title_from_question("x" * 81) == "x" * 80 + "…"


def test_list_all_maps_rows_and_empty(use):
    use(list_all=[ConversationSummary("conv_a", "A", WHEN)])
    assert service.list_all(None) == [
        {"conversation_id": "conv_a", "title": "A", "updated_at": WHEN}
    ]
    use(list_all=[])
    assert service.list_all(None) == []


def _walk(value):
    if isinstance(value, dict):
        for k, v in value.items():
            yield k
            yield from _walk(v)
    elif isinstance(value, list):
        for v in value:
            yield from _walk(v)
    else:
        yield value


def test_get_shapes_public_turns_in_order_and_hides_the_internal_id(use):
    cites = [
        {
            "id": "c1",
            "document_id": "doc_1",
            "title": "T1",
            "locator": "p. 1",
            "filename": "f",
            "text": "the passage",
        },
        # saved before passages were kept: no id, no text
        {"document_id": "doc_2", "title": "T2", "locator": "p. 2"},
    ]
    scope = [{"id": "col_1", "name": "HR"}]
    fake = use(
        get=ConversationRow(424242, "conv_a", "Title", scope),
        list_turns=[TurnRow("ans_1", "q", "a", False, cites, None)],
        indexed_document_ids={"doc_1"},
    )

    got = service.get(None, "conv_a")

    assert got == {
        "conversation_id": "conv_a",
        "title": "Title",
        "scope": scope,
        "turns": [
            {
                "answer_id": "ans_1",
                "question": "q",
                "answer": "a",
                "abstained": False,
                "scope": None,
                "citations": [
                    {
                        "id": "c1",
                        "document_id": "doc_1",
                        "title": "T1",
                        "locator": "p. 1",
                        "text": "the passage",
                        "indexed": True,
                    },
                    {
                        "id": None,
                        "document_id": "doc_2",
                        "title": "T2",
                        "locator": "p. 2",
                        "text": None,
                        "indexed": False,
                    },
                ],
            }
        ],
    }
    assert 424242 not in list(_walk(got))
    assert "id" not in got and all("id" not in t for t in got["turns"])
    assert [c[0] for c in fake.calls] == ["get", "list_turns", "indexed_document_ids"]
    assert fake.calls[1] == ("list_turns", 424242)


def test_get_without_turns_still_asks_for_indexed_documents(use):
    # kept from the old get: it queried documents even with no citations
    fake = use(
        get=ConversationRow(1, "conv_a", "T", None),
        list_turns=[],
        indexed_document_ids=set(),
    )

    assert service.get(None, "conv_a")["turns"] == []
    assert fake.calls[-1] == ("indexed_document_ids", [])


def test_get_unknown_is_not_found_and_stops(use):
    fake = use(get=None)

    with pytest.raises(NotFound, match="^Conversation not found$"):
        service.get(None, "conv_x")

    assert [c[0] for c in fake.calls] == ["get"]


def test_delete_unknown_is_not_found(use):
    use(delete=True)
    assert service.delete(None, "conv_a") is None
    use(delete=False)
    with pytest.raises(NotFound, match="^Conversation not found$"):
        service.delete(None, "conv_x")


class FakeConn:
    """Re-entrant like a real connection: nested transaction() is a savepoint."""

    def __init__(self):
        self.depth = 0
        self.events = []  # ("enter", depth) / ("exit", depth, exception type)

    def transaction(self):
        return self

    def __enter__(self):
        self.depth += 1
        self.events.append(("enter", self.depth))

    def __exit__(self, exc_type, exc, tb):
        self.events.append(("exit", self.depth, exc_type))
        self.depth -= 1


RESULT = {"answer": "a", "citations": [], "abstained": False}


@pytest.fixture
def answers(monkeypatch):
    """Replace record_answer; like the real one it opens no transaction, it runs in the caller's."""
    calls = []
    outcome = {"raises": None}

    def fake(conn, question, result, **kwargs):
        calls.append((question, result, kwargs))
        if outcome["raises"]:
            raise outcome["raises"]
        return "ans_1"

    monkeypatch.setattr(service, "record_answer", fake)
    return calls, outcome


def _turn(conn, **kw):
    kw = {"threshold": 0.3, "chat_model": "m", "embedding_model": "e", **kw}
    return service.record_turn(conn, "q", RESULT, **kw)


def test_record_turn_new_conversation(use, answers):
    calls, _ = answers
    fake = use(insert=7)
    conn = FakeConn()
    scope = [{"id": "col_1", "name": "HR"}]

    answer_id, conv = service.record_turn(
        conn,
        "  " + "x" * 90,
        RESULT,
        threshold=0.3,
        chat_model="m",
        embedding_model="e",
        scope=scope,
    )

    assert answer_id == "ans_1" and conv.startswith("conv_")
    assert fake.calls[0] == ("insert", conv, "x" * 80 + "…")
    assert calls == [
        (
            "  " + "x" * 90,
            RESULT,
            {
                "chat_model": "m",
                "embedding_model": "e",
                "threshold": 0.3,
                "conversation_id": 7,
                "scope": scope,
            },
        )
    ]
    assert fake.calls[1:] == [("touch", 7, scope)]
    assert 7 not in (answer_id, conv)
    assert conn.events == [("enter", 1), ("exit", 1, None)]


def test_record_turn_resumes_without_inserting(use, answers):
    calls, _ = answers
    fake = use(resolve=9)

    out = _turn(FakeConn(), conversation_id="conv_a", scope=None)

    assert out == ("ans_1", "conv_a")
    assert [c[0] for c in fake.calls] == ["resolve", "touch"]
    assert calls[0][2]["conversation_id"] == 9
    assert fake.calls[1] == ("touch", 9, None)


def test_record_turn_unknown_conversation_id_raises_and_records_nothing(use, answers):
    calls, _ = answers
    fake = use(resolve=None)
    conn = FakeConn()

    with pytest.raises(NotFound, match="^Conversation not found$"):
        _turn(conn, conversation_id="conv_missing")

    assert calls == []
    assert [c[0] for c in fake.calls] == ["resolve"]
    assert conn.events == [("enter", 1), ("exit", 1, NotFound)]


def test_record_turn_failure_skips_touch_and_rolls_back_the_outer_transaction(
    use, answers
):
    _, outcome = answers
    outcome["raises"] = RuntimeError("db down")
    fake = use(insert=7)
    conn = FakeConn()

    with pytest.raises(RuntimeError, match="db down"):
        _turn(conn)

    assert [c[0] for c in fake.calls] == ["insert"]
    assert conn.events == [("enter", 1), ("exit", 1, RuntimeError)]


def test_recorder_binds_models_and_resolves(use, answers):
    calls, _ = answers
    use(resolve=9)
    recorder = service.Recorder(FakeConn(), "chat-m", "embed-m")

    assert recorder.resolve("conv_a") is True
    use(resolve=None)
    assert recorder.resolve("conv_x") is False
    use(resolve=9)
    assert recorder("q", RESULT, 0.4, "conv_a", None) == ("ans_1", "conv_a")
    assert calls[0][2] == {
        "chat_model": "chat-m",
        "embedding_model": "embed-m",
        "threshold": 0.4,
        "conversation_id": 9,
        "scope": None,
    }


@pytest.mark.parametrize(
    ("env", "models"),
    [
        (
            {"PLUMBLINE_LLM": "chat-m", "PLUMBLINE_EMBEDDINGS": "embed-m"},
            ("chat-m", "embed-m"),
        ),
        ({}, ("", "")),
    ],
)
def test_get_recorder_builds_the_service_recorder_from_settings(env, models):
    recorder = get_recorder("conn", Settings.from_env(env))

    assert isinstance(recorder, service.Recorder)
    assert (recorder.chat_model, recorder.embedding_model) == models
