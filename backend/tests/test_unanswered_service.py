"""Service rules with a fake `repo` module: no Postgres."""

from datetime import UTC, datetime

import pytest

from plumbline.core.errors import InvalidInput, NotFound, PlumblineError, Unavailable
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
    when = WHEN if dismissed else None
    return Group(
        f"uq_{n}", f"Q{n}?", 1, WHEN, "not_in_documents", None, None, when, 0, False
    )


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


class FakeGraph:
    """Stands in for build_graph: records its arguments and each question asked."""

    def __init__(self, *results, fail=False):
        self.results = list(results)
        self.fail = fail
        self.built = []
        self.questions = []

    def __call__(self, retriever, llm, threshold):
        self.built.append((retriever, llm, threshold))
        return self

    def invoke(self, state):
        self.questions.append(state["question"])
        if self.fail:
            raise RuntimeError("SECRET model error")
        return self.results.pop(0)


REFUSED = {"answer": "no", "citations": [], "abstained": True}
CITED = {
    "answer": "x",
    "citations": [
        {"document_id": "doc_L", "title": "Leave policy"},
        {"document_id": "doc_O", "title": "Other"},
    ],
    "abstained": False,
}


@pytest.fixture
def graph(monkeypatch):
    def _graph(*results, fail=False):
        fake = FakeGraph(*results, fail=fail)
        monkeypatch.setattr(service, "build_graph", fake)
        return fake

    return _graph


def _writes(fake):
    return [c for c in fake.calls if c[0].startswith("mark_")]


def test_unavailable_is_a_core_error():
    assert issubclass(Unavailable, PlumblineError)


def test_recheck_cited_answer_resolves_with_the_first_citation(use, graph):
    fake = use(find_open_key="q?", latest_question="Q?")
    g = graph(CITED)

    out = service.recheck(None, "uq_a", "retriever", "llm", 0.3)

    assert out == {"resolved": True, "document_title": "Leave policy"}
    assert g.built == [("retriever", "llm", 0.3)]
    assert g.questions == ["Q?"]
    assert _writes(fake) == [("mark_resolved", "uq_a", "doc_L", "Leave policy")]


def test_recheck_refusal_stamps_the_group_and_a_later_cited_one_resolves_it(use, graph):
    fake = use(find_open_key="q?", latest_question="Q?")
    graph(REFUSED, CITED)

    assert service.recheck(None, "uq_a", None, None, 0.3) == {"resolved": False}
    assert _writes(fake) == [("mark_rechecked", "uq_a")]

    assert service.recheck(None, "uq_a", None, None, 0.3)["resolved"] is True
    assert _writes(fake)[-1] == ("mark_resolved", "uq_a", "doc_L", "Leave policy")


def test_recheck_unknown_or_dismissed_is_not_found_and_asks_nothing(use, graph):
    g = graph(CITED)
    fake = use(find_open_key=None)

    with pytest.raises(NotFound, match="^Not found$"):
        service.recheck(None, "uq_nope", None, None, 0.3)

    assert g.questions == [] and _writes(fake) == []


def test_recheck_group_without_events_is_not_found(use, graph):
    use(find_open_key="q?", latest_question=None)
    g = graph(CITED)

    with pytest.raises(NotFound):
        service.recheck(None, "uq_a", None, None, 0.3)

    assert g.questions == []


def test_recheck_failing_graph_is_unavailable_with_no_write(use, graph):
    fake = use(find_open_key="q?", latest_question="Q?")
    graph(fail=True)

    with pytest.raises(Unavailable, match="^Re-check failed$") as exc:
        service.recheck(None, "uq_a", None, None, 0.3)

    assert isinstance(exc.value.__cause__, RuntimeError)
    assert _writes(fake) == []


def test_recheck_failing_lookup_is_unavailable(monkeypatch, graph):
    class Boom(FakeRepo):
        def find_open_key(self, conn, public_id):
            raise RuntimeError("db down")

    graph(CITED)
    monkeypatch.setattr(service, "repo", Boom())

    with pytest.raises(Unavailable, match="^Re-check failed$"):
        service.recheck(None, "uq_a", None, None, 0.3)


class FakeRunner:
    def __init__(self, created=True):
        self.created, self.submitted = created, []

    def submit(self, kind, payload):
        self.submitted.append((kind, payload))
        return "job_x", self.created


def test_start_recheck_all_snapshots_the_listed_open_ids(use):
    fake = use(list_rows=[_group(1), _group(2, dismissed=True), _group(3)])
    runner = FakeRunner(created=False)

    assert service.start_recheck_all(None, runner, 30) == ("job_x", False)

    assert fake.calls == [("list_rows", 30)]
    assert runner.submitted == [("recheck_all", {"days": 30, "ids": ["uq_1", "uq_3"]})]


def test_start_recheck_all_caps_the_snapshot_at_the_list_limit(use):
    use(list_rows=[_group(i) for i in range(service.LIMIT + 1)])
    runner = FakeRunner()

    service.start_recheck_all(None, runner, None)

    assert len(runner.submitted[0][1]["ids"]) == service.LIMIT


def test_start_recheck_all_rejects_invalid_days_and_submits_nothing(use):
    use()
    runner = FakeRunner()

    with pytest.raises(service.InvalidDays):
        service.start_recheck_all(None, runner, 5)

    assert runner.submitted == []


def test_recheck_all_counts_failed_ids_and_reports_progress(monkeypatch, graph):
    class Repo(FakeRepo):
        def find_open_key(
            self, conn, public_id
        ):  # uq_gone: dismissed since the snapshot
            return None if public_id == "uq_gone" else "q?"

    monkeypatch.setattr(service, "repo", Repo(latest_question="Q?"))
    g = graph(CITED, REFUSED, CITED)
    ticks = []

    out = service.recheck_all(
        None,
        {"ids": ["uq_a", "uq_gone", "uq_b", "uq_c"]},
        retriever=None,
        llm=None,
        threshold=0.3,
        progress=lambda done, total: ticks.append((done, total)),
    )

    assert out == {"resolved": 2, "still": 1, "failed": ["uq_gone"]}
    assert ticks == [(0, 4), (1, 4), (2, 4), (3, 4), (4, 4)]
    assert len(g.questions) == 3


def test_recheck_all_goes_on_after_a_failing_recheck(use, graph):
    use(find_open_key="q?", latest_question="Q?")
    graph(fail=True)

    out = service.recheck_all(
        None,
        {"ids": ["uq_a", "uq_b"]},
        retriever=None,
        llm=None,
        threshold=0.3,
        progress=lambda done, total: None,
    )

    assert out == {"resolved": 0, "still": 0, "failed": ["uq_a", "uq_b"]}
