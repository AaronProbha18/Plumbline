"""Chat turn rules with a fake graph, recorder and scoper: no Postgres."""

import pytest
from fake_retriever import FakeRetriever

from plumbline.core.errors import NotFound
from plumbline.core.retrieval import Scope
from plumbline.features.chat import service
from plumbline.features.chat.schemas import ChatRequest, Message


def _request(**kw):
    return ChatRequest(messages=[Message(role="user", content="What now?")], **kw)


class FakeGraph:
    def __init__(self, result=None, raises=None):
        self.result = result
        self.raises = raises
        self.built = []
        self.invoked = []

    def __call__(self, search, llm, threshold):
        self.built.append((search, llm, threshold))
        return self

    def invoke(self, state):
        self.invoked.append(state)
        if self.raises:
            raise self.raises
        return dict(self.result)


class FakeRecorder:
    def __init__(self, known=(), raises=None):
        self.known = set(known)
        self.raises = raises
        self.calls = []

    def resolve(self, conversation_id):
        return conversation_id in self.known

    def __call__(self, question, result, threshold, conversation_id, scope):
        if self.raises:
            raise self.raises
        self.calls.append((question, dict(result), threshold, conversation_id, scope))
        return "ans_1", conversation_id or "conv_new"


class Scoper:
    def __init__(self, scope=None):
        self.scope = scope
        self.calls = []

    def __call__(self, ids):
        self.calls.append(ids)
        return self.scope


ANSWERED = {
    "answer": "Refunds take 14 days.  Done",
    "abstained": False,
    "citations": [
        {"document_id": "doc_1", "title": "T", "filename": "f.pdf", "locator": "p. 1"}
    ],
}
ABSTAINED = {"answer": "No idea.", "abstained": True, "citations": []}


@pytest.fixture
def graph(monkeypatch):
    def _use(result=ANSWERED, raises=None):
        fake = FakeGraph(result, raises)
        monkeypatch.setattr(service, "build_graph", fake)
        return fake

    return _use


def _run(recorder=None, scoper=None, request=None, search=None, left_out=None):
    return service.answer(
        request or _request(),
        search=search or FakeRetriever(),
        llm="llm",
        recorder=recorder or FakeRecorder(),
        scoper=scoper or Scoper(),
        left_out=left_out or (lambda scope: 0),
        threshold=0.3,
    )


def test_unknown_conversation_raises_not_found_before_anything_runs(graph):
    fake = graph()
    scoper = Scoper()
    recorder = FakeRecorder()

    with pytest.raises(NotFound, match="^Conversation not found$"):
        _run(
            recorder=recorder,
            scoper=scoper,
            request=_request(conversation_id="conv_missing"),
        )

    assert fake.built == [] and scoper.calls == [] and recorder.calls == []


def test_empty_scope_short_circuits_without_the_graph(graph):
    fake = graph()
    scope = {"has_documents": False, "pks": [], "scope": []}

    events = _run(
        scoper=Scoper(scope),
        recorder=FakeRecorder(known={"conv_1"}),
        request=_request(conversation_id="conv_1", scope=["col_1"]),
    )

    assert events == [
        ("scope_empty", {"message": "The selected collections have no documents."}),
        ("done", {"answer_id": None, "conversation_id": "conv_1"}),
    ]
    assert fake.built == []


def test_scoped_refusal_names_the_collections_and_is_recorded(graph):
    graph(ABSTAINED)
    recorder = FakeRecorder()
    scope = {
        "has_documents": True,
        "pks": [1, 2],
        "scope": [{"id": "col_1", "name": "A"}, {"id": "col_2", "name": "B"}],
    }

    events = _run(scoper=Scoper(scope), recorder=recorder)

    assert events == [
        ("abstain", {"message": "I can't answer that from A, B."}),
        ("done", {"answer_id": "ans_1", "conversation_id": "conv_new"}),
    ]
    assert recorder.calls[0][1]["answer"] == "I can't answer that from A, B."
    assert recorder.calls[0][4] == scope["scope"]


def test_unscoped_refusal_keeps_the_graph_text(graph):
    graph(ABSTAINED)

    events = _run()

    assert events[0] == ("abstain", {"message": "No idea."})


@pytest.mark.parametrize("who", ["graph", "recorder"])
def test_failure_logs_and_streams_only_an_error(graph, who, caplog):
    graph(raises=RuntimeError("boom") if who == "graph" else None)
    recorder = FakeRecorder(raises=RuntimeError("db") if who == "recorder" else None)

    events = _run(recorder=recorder)

    assert events == [("error", {"message": "answer generation failed"})]
    assert "answer generation failed" in caplog.text


def test_conversation_deleted_mid_request_is_an_error_event(graph):
    fake = graph()
    recorder = FakeRecorder(known={"conv_1"}, raises=NotFound("Conversation not found"))

    events = _run(recorder=recorder, request=_request(conversation_id="conv_1"))

    assert fake.invoked == [{"question": "What now?", "scope": Scope()}]
    assert events == [("error", {"message": "answer generation failed"})]


def test_citations_lose_filename_and_text_splits_into_deltas(graph):
    graph()

    events = _run()

    assert events == [
        ("delta", {"text": "Refunds "}),
        ("delta", {"text": "take "}),
        ("delta", {"text": "14 "}),
        ("delta", {"text": "days.  "}),
        ("delta", {"text": "Done"}),
        (
            "citations",
            {"citations": [{"document_id": "doc_1", "title": "T", "locator": "p. 1"}]},
        ),
        ("done", {"answer_id": "ans_1", "conversation_id": "conv_new"}),
    ]


def test_scoped_search_passes_the_pks_in_the_graph_scope(graph):
    fake = graph()
    retriever = FakeRetriever()
    scope = {"has_documents": True, "pks": [4, 5], "scope": [{"id": "c", "name": "A"}]}

    _run(scoper=Scoper(scope), search=retriever, request=_request(scope=["c"]))

    assert fake.built[0] == (retriever, "llm", 0.3)
    assert fake.invoked[0]["scope"] == Scope((4, 5))


def test_unscoped_search_passes_the_all_documents_scope(graph):
    fake = graph()
    retriever = FakeRetriever()

    _run(search=retriever)

    assert fake.built[0] == (retriever, "llm", 0.3)
    assert fake.invoked[0]["scope"] == Scope()


@pytest.mark.parametrize(
    ("skipped", "message"),
    [
        (1, "1 document uses another embedding model and wasn't searched."),
        (3, "3 documents use another embedding model and weren't searched."),
    ],
)
def test_abstaining_with_documents_left_out_says_so(graph, skipped, message):
    graph(ABSTAINED)
    recorder, asked = FakeRecorder(), []

    def left_out(scope):
        asked.append(scope)
        return skipped

    events = _run(recorder=recorder, left_out=left_out)

    assert events[0] == ("abstain", {"message": message})
    assert asked == [Scope()]
    recorded = recorder.calls[0][1]
    assert (recorded["answer"], recorded["not_searched"]) == (message, skipped)


def test_left_out_wording_replaces_the_scoped_refusal(graph):
    graph(ABSTAINED)
    scope = {"has_documents": True, "pks": [1], "scope": [{"id": "col_1", "name": "A"}]}
    asked = []

    events = _run(scoper=Scoper(scope), left_out=lambda s: asked.append(s) or 2)

    assert events[0][1]["message"].startswith("2 documents use another")
    assert asked == [Scope((1,))]


def test_an_answer_never_asks_what_was_left_out(graph):
    graph(ANSWERED)

    def left_out(scope):
        raise AssertionError("not asked")

    assert _run(left_out=left_out)[-1][0] == "done"
