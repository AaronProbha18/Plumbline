import json

import pytest
from fake_retriever import FakeRetriever
from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import FakeListChatModel

from plumbline.api.app import app
from plumbline.api.deps import (
    get_left_out,
    get_llm,
    get_recorder,
    get_retriever,
    get_scoper,
)
from plumbline.core.retrieval import RetrievedChunk, Scope

ANSWER = "Refunds take 14 days [c1]. Footwear gets 30 days [c2]."


def _chunk(i: int, score: float) -> RetrievedChunk:
    return RetrievedChunk(
        100 + i, f"doc_{i}", f"Doc {i}", f"p. {i}", f"text {i}", score, f"f{i}.pdf"
    )


class RecordingLLM:
    def __init__(self, reply=ANSWER, fail=False):
        self.model, self.fail, self.calls = (
            FakeListChatModel(responses=[reply]),
            fail,
            0,
        )

    def invoke(self, prompt):
        self.calls += 1
        if self.fail:
            raise ConnectionError("secret-host:11434 refused")
        return self.model.invoke(prompt)


class FakeRecorder:
    def __init__(self):
        self.calls = []
        self.conversation_ids = []
        self.scopes = []
        self.known = {"conv_KNOWN"}

    def resolve(self, conversation_id):
        return conversation_id in self.known

    def __call__(self, question, result, threshold, conversation_id=None, scope=None):
        self.scopes.append(scope)
        self.calls.append((question, result, threshold))
        self.conversation_ids.append(conversation_id)
        return "ans_FAKE", conversation_id or "conv_NEW"


@pytest.fixture
def recorder():
    return FakeRecorder()


@pytest.fixture
def chat(monkeypatch, recorder):
    monkeypatch.delenv("PLUMBLINE_ABSTAIN_THRESHOLD", raising=False)

    def run(
        chunks,
        llm=None,
        question="What is the refund window?",
        recorder=recorder,
        conversation_id=None,
        scope=None,
        scoper=None,
        retriever=None,
        left_out=0,
    ):
        llm = llm or RecordingLLM()
        app.dependency_overrides[get_left_out] = lambda: lambda scope: left_out
        app.dependency_overrides[get_retriever] = lambda: (
            retriever or FakeRetriever(chunks)
        )
        app.dependency_overrides[get_scoper] = lambda: scoper or (lambda ids: None)
        app.dependency_overrides[get_llm] = lambda: llm
        app.dependency_overrides[get_recorder] = lambda: recorder
        body = {"messages": [{"role": "user", "content": question}]}
        if conversation_id:
            body["conversation_id"] = conversation_id
        if scope is not None:
            body["scope"] = scope
        r = TestClient(app).post("/chat", json=body)
        assert r.status_code == 200
        assert r.headers["content-type"].startswith("text/event-stream")
        events = []
        for block in r.text.strip().split("\n\n"):
            name, data = block.split("\n")
            events.append(
                (name.removeprefix("event: "), json.loads(data.removeprefix("data: ")))
            )
        return events, llm

    yield run
    app.dependency_overrides.clear()


def test_answer_event_order(chat):
    events, _ = chat([_chunk(1, 0.9), _chunk(2, 0.8)])
    names = [n for n, _ in events]

    assert names[-2:] == ["citations", "done"]
    assert set(names[:-2]) == {"delta"}
    assert "".join(d["text"] for n, d in events if n == "delta") == ANSWER
    assert events[-2][1]["citations"] == [
        {
            "id": "c1",
            "document_id": "doc_1",
            "title": "Doc 1",
            "locator": "p. 1",
            "text": "text 1",
        },
        {
            "id": "c2",
            "document_id": "doc_2",
            "title": "Doc 2",
            "locator": "p. 2",
            "text": "text 2",
        },
    ]


def test_no_confidence_field_anywhere(chat):
    events, _ = chat([_chunk(1, 0.9), _chunk(2, 0.8)])

    body = json.dumps([d for _, d in events])
    for key in ("confidence", "score", "chunk_id"):
        assert f'"{key}"' not in body


def test_abstain_events(chat):
    events, llm = chat([_chunk(1, 0.1)])

    assert [n for n, _ in events] == ["abstain", "done"]
    assert events[0][1]["message"]
    assert llm.calls == 0


def test_empty_index_abstains_without_llm(chat):
    events, llm = chat([])

    assert [n for n, _ in events] == ["abstain", "done"]
    assert llm.calls == 0


def test_threshold_from_env(chat, monkeypatch):
    monkeypatch.setenv("PLUMBLINE_ABSTAIN_THRESHOLD", "0.6")
    assert chat([_chunk(1, 0.5)])[0][0][0] == "abstain"

    monkeypatch.setenv("PLUMBLINE_ABSTAIN_THRESHOLD", "0.4")
    assert chat([_chunk(1, 0.5)], RecordingLLM("Yes [c1]."))[0][0][0] == "delta"


def test_provider_error_sends_error_event(chat):
    events, _ = chat([_chunk(1, 0.9)], RecordingLLM(fail=True))

    assert events == [("error", {"message": "answer generation failed"})]


@pytest.mark.parametrize(
    "messages",
    [[], [{"role": "assistant", "content": "hi"}], [{"role": "user", "content": " "}]],
)
def test_invalid_request_422(messages, recorder):
    app.dependency_overrides[get_retriever] = FakeRetriever
    app.dependency_overrides[get_scoper] = lambda: lambda ids: None
    app.dependency_overrides[get_llm] = RecordingLLM
    app.dependency_overrides[get_recorder] = lambda: recorder
    app.dependency_overrides[get_left_out] = lambda: lambda scope: 0
    try:
        r = TestClient(app).post("/chat", json={"messages": messages})
    finally:
        app.dependency_overrides.clear()

    assert r.status_code == 422


def test_done_carries_answer_id_for_answers_and_abstentions(chat, recorder):
    answered, _ = chat([_chunk(1, 0.9), _chunk(2, 0.8)])
    abstained, _ = chat([_chunk(1, 0.1)])

    done = {"answer_id": "ans_FAKE", "conversation_id": "conv_NEW"}
    assert answered[-1] == ("done", done)
    assert abstained[-1] == ("done", done)
    assert [r["abstained"] for _, r, _ in recorder.calls] == [False, True]


def test_recorder_gets_question_answer_and_filename(chat, recorder):
    chat([_chunk(1, 0.9), _chunk(2, 0.8)], question="Refund window?")

    question, result, threshold = recorder.calls[0]
    assert question == "Refund window?"
    assert result["answer"] == ANSWER
    assert [c["filename"] for c in result["citations"]] == ["f1.pdf", "f2.pdf"]
    assert threshold == 0.3


def test_citations_event_never_has_filename(chat):
    events, _ = chat([_chunk(1, 0.9), _chunk(2, 0.8)])

    assert '"filename"' not in json.dumps([d for n, d in events if n == "citations"])


def test_error_path_records_nothing_and_has_no_answer_id(chat, recorder):
    events, _ = chat([_chunk(1, 0.9)], RecordingLLM(fail=True))

    assert recorder.calls == []
    assert "answer_id" not in json.dumps(events)


def test_recording_failure_sends_error_not_the_answer(chat):
    def boom(*a):
        raise ConnectionError("db-host refused")

    events, _ = chat([_chunk(1, 0.9), _chunk(2, 0.8)], recorder=boom)

    assert events == [("error", {"message": "answer generation failed"})]


def test_follow_up_joins_the_conversation(chat, recorder):
    events, _ = chat([_chunk(1, 0.9), _chunk(2, 0.8)], conversation_id="conv_KNOWN")

    assert recorder.conversation_ids == ["conv_KNOWN"]
    assert events[-1] == (
        "done",
        {"answer_id": "ans_FAKE", "conversation_id": "conv_KNOWN"},
    )


def test_unknown_conversation_is_404_before_answering(recorder):
    llm = RecordingLLM()
    app.dependency_overrides[get_retriever] = lambda: FakeRetriever([_chunk(1, 0.9)])
    app.dependency_overrides[get_scoper] = lambda: lambda ids: None
    app.dependency_overrides[get_llm] = lambda: llm
    app.dependency_overrides[get_recorder] = lambda: recorder
    app.dependency_overrides[get_left_out] = lambda: lambda scope: 0
    try:
        r = TestClient(app).post(
            "/chat",
            json={
                "messages": [{"role": "user", "content": "q"}],
                "conversation_id": "conv_missing",
            },
        )
    finally:
        app.dependency_overrides.clear()

    assert r.status_code == 404
    assert r.json() == {"detail": "Conversation not found"}
    assert llm.calls == 0
    assert recorder.calls == []


def test_failed_answer_creates_no_conversation(chat, recorder):
    events, _ = chat([_chunk(1, 0.9)], RecordingLLM(fail=True))

    assert recorder.calls == []
    assert "conversation_id" not in json.dumps(events)


def _scoper(known: dict[str, tuple[int, str]], has_documents=True):
    """Stub resolver: unknown public ids are dropped, like the real one."""

    def resolve(ids):
        if not ids:
            return None
        hit = [(i, *known[i]) for i in ids if i in known]
        return {
            "pks": [pk for _, pk, _ in hit],
            "scope": [{"id": i, "name": n} for i, _, n in hit],
            "has_documents": has_documents and bool(hit),
        }

    return resolve


def test_scope_collection_ids_reach_the_retriever(chat):
    retriever = FakeRetriever([_chunk(1, 0.9), _chunk(2, 0.8)])

    events, _ = chat(
        [],
        scope=["col_HR", "col_GONE"],
        scoper=_scoper({"col_HR": (7, "HR Policies")}),
        retriever=retriever,
    )

    assert [scope for _, scope, _ in retriever.calls] == [
        Scope((7,))
    ]  # unknown id dropped
    assert events[-1][0] == "done" and "citations" in [n for n, _ in events]


def test_no_scope_searches_all_documents(chat):
    retriever = FakeRetriever([_chunk(1, 0.9), _chunk(2, 0.8)])

    events, _ = chat([], scope=[], retriever=retriever)

    assert events[-1][0] == "done"
    assert [scope for _, scope, _ in retriever.calls] == [Scope()]


@pytest.mark.parametrize("known", [{}, {"col_HR": (7, "HR Policies")}])
def test_empty_scope_streams_scope_empty_and_records_nothing(chat, recorder, known):
    events, llm = chat(
        [_chunk(1, 0.9)],
        scope=["col_HR"],
        scoper=_scoper(known, has_documents=False),
    )

    assert events == [
        ("scope_empty", {"message": "The selected collections have no documents."}),
        ("done", {"answer_id": None, "conversation_id": None}),
    ]
    assert llm.calls == 0
    assert recorder.calls == []


def test_scoped_refusal_names_the_scope_and_is_recorded_with_it(chat, recorder):
    known = {"col_HR": (7, "HR Policies"), "col_IT": (8, "IT")}
    events, _ = chat(
        [],
        scope=["col_IT", "col_HR"],
        scoper=_scoper(known),
        retriever=FakeRetriever([_chunk(1, 0.1)]),
    )

    assert events[0] == (
        "abstain",
        {"message": "I can't answer that from IT, HR Policies."},
    )
    assert recorder.calls[0][1]["answer"] == events[0][1]["message"]
    assert recorder.scopes == [
        [{"id": "col_IT", "name": "IT"}, {"id": "col_HR", "name": "HR Policies"}]
    ]


def test_unscoped_refusal_keeps_the_default_message_and_null_scope(chat, recorder):
    events, _ = chat([_chunk(1, 0.1)])

    assert events[0][1]["message"] == "I can't answer that from the indexed documents."
    assert recorder.scopes == [None]


def test_refusal_with_documents_left_out_names_how_many_and_is_not_unanswered(
    chat, recorder
):
    events, _ = chat([_chunk(1, 0.1)], left_out=2)

    assert events[0] == (
        "abstain",
        {"message": "2 documents use another embedding model and weren't searched."},
    )
    assert recorder.calls[0][1]["not_searched"] == 2
