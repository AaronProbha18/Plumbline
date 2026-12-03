"""Service rules with a fake `repo` module: no Postgres."""

from datetime import UTC, datetime

import pytest

from plumbline.core.errors import InvalidInput, NotFound
from plumbline.features.unanswered import service
from plumbline.features.unanswered.repo import Group
from plumbline.features.unanswered.schemas import DismissRequest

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


def _group(n, dismissed=False):
    return Group(f"uq_{n}", f"Q{n}?", 1, WHEN, "not_in_documents", None, None,
                 WHEN if dismissed else None, 0, False)  # fmt: skip


def test_errors_are_request_errors():
    assert issubclass(service.InvalidDays, InvalidInput)
    assert issubclass(service.ReasonRequired, InvalidInput)


@pytest.mark.parametrize("days", [0, 5, 31, 365])
def test_invalid_days_never_reaches_the_repo(use, days):
    fake = use()

    with pytest.raises(service.InvalidDays, match="^days must be 7, 30 or 90$"):
        service.list_groups(None, days)

    assert fake.calls == []


@pytest.mark.parametrize("days", [None, 7, 30, 90])
def test_valid_days_are_passed_through(use, days):
    fake = use(list_rows=[])

    assert service.list_groups(None, days)["items"] == []
    assert fake.calls == [("list_rows", days)]


def test_split_counts_and_item_shape(use):
    use(list_rows=[_group(1), _group(2, dismissed=True), _group(3)])

    open_ = service.list_groups(None, None)
    hidden = service.list_groups(None, None, dismissed=True)

    assert [i["id"] for i in open_["items"]] == ["uq_1", "uq_3"]
    assert [i["id"] for i in hidden["items"]] == ["uq_2"]
    assert open_["counts"] == hidden["counts"] == {"open": 2, "dismissed": 1}
    assert list(open_["items"][0]) == [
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
    ]


def test_items_are_capped_but_counts_are_not(use):
    use(list_rows=[_group(i) for i in range(service.LIMIT + 1)])

    out = service.list_groups(None, None)

    assert len(out["items"]) == service.LIMIT
    assert out["counts"] == {"open": service.LIMIT + 1, "dismissed": 0}


def test_dismiss_unknown_is_not_found_and_writes_nothing(use):
    fake = use(find_key=None)

    with pytest.raises(NotFound, match="^Not found$"):
        service.dismiss(None, "uq_nope", DismissRequest())

    assert [c[0] for c in fake.calls] == ["find_key"]


def test_dismiss_refusal_needs_no_reason(use):
    fake = use(find_key="q?", latest_is_refusal=True)

    assert service.dismiss(None, "uq_a", DismissRequest()) is None

    assert fake.calls[-1] == ("mark_dismissed", "uq_a", None, None)


def test_dismiss_marked_wrong_needs_a_reason(use):
    fake = use(find_key="q?", latest_is_refusal=False)

    with pytest.raises(
        service.ReasonRequired,
        match="^a reason is required for a Marked wrong question$",
    ):
        service.dismiss(None, "uq_a", DismissRequest(note="only a note"))
    assert "mark_dismissed" not in [c[0] for c in fake.calls]

    service.dismiss(None, "uq_a", DismissRequest(reason="fixed", note="n"))
    assert fake.calls[-1] == ("mark_dismissed", "uq_a", "fixed", "n")


def test_restore_unknown_is_not_found(use):
    use(mark_restored=True)
    assert service.restore(None, "uq_a") is None
    use(mark_restored=False)
    with pytest.raises(NotFound, match="^Not found$"):
        service.restore(None, "uq_nope")


def test_ensure_row_is_a_pass_through(use):
    fake = use()

    assert service.ensure_row(None, "ans_1") is None

    assert fake.calls == [("ensure_row", "ans_1")]
