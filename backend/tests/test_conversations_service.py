"""Service rules with a fake `repo` module: no Postgres."""

from datetime import UTC, datetime

import pytest

from plumbline.core.errors import InvalidInput, NotFound
from plumbline.features.conversations import service
from plumbline.features.conversations.repo import (
    ConversationRow,
    ConversationSummary,
    TurnRow,
)

WHEN = datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC)
WHEN_ISO = "2026-01-02T03:04:05+00:00"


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


def test_rename_returns_public_dict_with_offset_iso_and_unknown_is_not_found(use):
    use(update_title=ConversationSummary("conv_a", "New", WHEN))
    assert service.rename(None, "conv_a", "New") == {
        "conversation_id": "conv_a",
        "title": "New",
        "updated_at": WHEN_ISO,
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
        {"conversation_id": "conv_a", "title": "A", "updated_at": WHEN_ISO}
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
        {"document_id": "doc_1", "title": "T1", "locator": "p. 1", "filename": "f"},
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
                        "document_id": "doc_1",
                        "title": "T1",
                        "locator": "p. 1",
                        "indexed": True,
                    },
                    {
                        "document_id": "doc_2",
                        "title": "T2",
                        "locator": "p. 2",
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
