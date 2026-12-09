from pathlib import Path

from fake_retriever import FakeRetriever
from langchain_core.language_models.fake_chat_models import FakeListChatModel

from plumbline.answering.graph import _classify, build_graph
from plumbline.answering.prompts import ABSTAIN_MESSAGE
from plumbline.answering.retrieval import DEFAULT_TOP_K
from plumbline.core.retrieval import RetrievedChunk, Scope


def _chunk(i: int, score: float) -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id=100 + i,
        document_id=f"doc_{i}",
        title=f"Doc {i}",
        locator=f"p. {i}",
        text=f"text {i}",
        score=score,
    )


class RecordingLLM:
    def __init__(self, *replies: str):
        self.model = FakeListChatModel(responses=list(replies))
        self.prompts: list[str] = []

    def invoke(self, prompt):
        self.prompts.append(prompt)
        return self.model.invoke(prompt)


def _state():
    return {"question": "What is the refund window?", "scope": Scope()}


def _run(chunks, reply="unused", threshold=0.3):
    llm = RecordingLLM(*([reply] if isinstance(reply, str) else reply))
    graph = build_graph(FakeRetriever(chunks), llm, threshold=threshold)
    return graph.invoke(_state()), llm


def test_answer_with_citations():
    result, _ = _run([_chunk(1, 0.9)], "Refunds take 14 days [c1].")

    assert result["abstained"] is False
    assert result["answer"] == "Refunds take 14 days [c1]."
    assert result["citations"] == [
        {
            "id": "c1",
            "document_id": "doc_1",
            "title": "Doc 1",
            "filename": "",
            "locator": "p. 1",
            "text": "text 1",
        }
    ]


def test_only_cited_chunks_returned():
    chunks = [_chunk(1, 0.9), _chunk(2, 0.8), _chunk(3, 0.7)]

    result, _ = _run(chunks, "Shoes: 30 days [c2]. Worn indoors is fine [c2].")

    assert [c["id"] for c in result["citations"]] == ["c2"]
    assert result["citations"][0]["title"] == "Doc 2"


def test_below_threshold_abstains_without_llm():
    result, llm = _run([_chunk(1, 0.1)], threshold=0.3)

    assert result["abstained"] and result["citations"] == []
    assert result["answer"] == ABSTAIN_MESSAGE
    assert llm.prompts == []


def test_empty_index_abstains_without_llm():
    result, llm = _run([])

    assert result["abstained"] and result["citations"] == []
    assert llm.prompts == []


def test_model_says_not_in_sources():
    result, _ = _run([_chunk(1, 0.9)], "NOT_IN_SOURCES")

    assert result["abstained"] and result["citations"] == []


def test_uncited_answer_is_abstention():
    result, _ = _run([_chunk(1, 0.9)], "Probably 30 days.")

    assert result["abstained"] and result["citations"] == []


def test_prompt_contains_sources():
    _, llm = _run([_chunk(1, 0.9), _chunk(2, 0.8)], "x [c1]")

    (prompt,) = llm.prompts
    assert "[c1] (Doc 1, p. 1)\ntext 1" in prompt
    assert "[c2] (Doc 2, p. 2)\ntext 2" in prompt
    assert "NOT_IN_SOURCES" in prompt
    assert "What is the refund window?" in prompt


def test_prompt_asks_answer_first_with_worked_example():
    _, llm = _run([_chunk(1, 0.9)], "x [c1]")

    (prompt,) = llm.prompts
    assert "answer sentence first" in prompt
    assert "Never reply with citations alone" in prompt
    assert "Answer: The office opens at 9am [c1]." in prompt


def test_retried_flag():
    good, _ = _run([_chunk(1, 0.9)], "Refunds take 14 days [c1].")
    fixed, _ = _run([_chunk(1, 0.9)], ["Probably 30 days.", "30 days [c1]."])
    failed, _ = _run([_chunk(1, 0.9)], ["[c1]", "[c1]"])
    refused, _ = _run([_chunk(1, 0.9)], "NOT_IN_SOURCES")

    assert [r["retried"] for r in (good, fixed, failed, refused)] == [
        False,
        True,
        True,
        False,
    ]


def test_citation_only_is_retried_then_answered():
    result, llm = _run([_chunk(1, 0.9)], ["[c1]", "Refunds take 14 days [c1]."])

    assert not result["abstained"]
    assert result["answer"] == "Refunds take 14 days [c1]."
    assert [c["id"] for c in result["citations"]] == ["c1"]
    assert len(llm.prompts) == 2
    assert "no answer text" in str(llm.prompts[1])


def test_citation_only_twice_abstains_after_two_calls():
    result, llm = _run([_chunk(1, 0.9)], ["[c1]", "[c1]"])

    assert result["abstained"] and result["citations"] == []
    assert result["answer"] == ABSTAIN_MESSAGE
    assert len(llm.prompts) == 2


def test_text_without_valid_citation_is_retried_then_answered():
    result, llm = _run([_chunk(1, 0.9)], ["Probably 30 days.", "30 days [c1]."])

    assert not result["abstained"] and result["answer"] == "30 days [c1]."
    assert len(llm.prompts) == 2
    assert "cited no source" in str(llm.prompts[1])


def test_text_without_valid_citation_twice_abstains():
    result, llm = _run([_chunk(1, 0.9)], ["Probably 30 days.", "Maybe 14 [c9]."])

    assert result["abstained"] and len(llm.prompts) == 2


def test_not_in_sources_is_not_retried():
    result, llm = _run([_chunk(1, 0.9)], ["NOT_IN_SOURCES", "x [c1]"])

    assert result["abstained"] and len(llm.prompts) == 1


def test_out_of_range_marker_plus_valid_is_citation_only():
    assert _classify("[40] [c1]", 1) == "retry_no_text"
    assert _classify("", 1) == "retry_no_text"
    assert _classify("[40] 14 days", 1) == "retry_no_citation"
    assert _classify("14 days [c1]", 1) == "answer"


def test_the_graph_retrieves_with_the_scope_it_is_given():
    retriever = FakeRetriever()

    build_graph(retriever, RecordingLLM("unused")).invoke(
        {"question": "Q?", "scope": Scope((3,))}
    )

    assert retriever.calls == [("Q?", Scope((3,)), DEFAULT_TOP_K)]


def test_the_graph_retrieves_with_default_top_k_unless_told_otherwise():
    retriever = FakeRetriever()
    llm = RecordingLLM("unused")
    state = {"question": "Q?", "scope": Scope()}

    build_graph(retriever, llm).invoke(state)
    build_graph(retriever, llm, top_k=2).invoke(state)

    assert [k for _, _, k in retriever.calls] == [DEFAULT_TOP_K, 2]
    assert DEFAULT_TOP_K == 5  # the value answering has always used


def test_prompt_bytes_unchanged():
    chunks = [_chunk(1, 0.9), _chunk(2, 0.8)]
    llm = RecordingLLM("x [c1]")

    build_graph(FakeRetriever(chunks), llm).invoke(_state())

    fixture = Path(__file__).parent / "fixtures" / "prompt_parity.txt"
    assert llm.prompts[0].encode("utf-8") == fixture.read_bytes()
