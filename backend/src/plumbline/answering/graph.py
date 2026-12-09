"""Answer graph: retrieve -> generate | abstain (design D7)."""

import re
from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph

from plumbline.answering.prompts import (
    ABSTAIN_MESSAGE,
    NOT_IN_SOURCES,
    PROMPT,
    RETRY_NO_CITATION,
    RETRY_NO_TEXT,
)
from plumbline.answering.retrieval import DEFAULT_TOP_K
from plumbline.core.protocols import Retriever
from plumbline.core.retrieval import RetrievedChunk, Scope

# Calibrated in rag-foundation task 7.4 (M1 baseline): 0.2 did not raise correctness,
# so 0.3 stays. Changing it is an answer-quality change: re-run the evals.
DEFAULT_THRESHOLD = 0.3


class State(TypedDict, total=False):
    question: str
    scope: Scope  # required input: a missing scope must fail, not search everything
    chunks: list[RetrievedChunk]
    answer: str
    citations: list[dict]
    abstained: bool
    retried: bool


def _cited(reply: str, n_chunks: int) -> list[int]:
    cited = []
    for n in re.findall(r"\[c(\d+)\]", reply):
        i = int(n)
        if 1 <= i <= n_chunks and i not in cited:
            cited.append(i)
    return cited


def _classify(
    reply: str, n_chunks: int
) -> Literal["abstain", "retry_no_text", "retry_no_citation", "answer"]:
    if NOT_IN_SOURCES in reply:
        return "abstain"
    # Dropping every bracketed token leaves nothing: the reply was citations only.
    if not any(ch.isalnum() for ch in re.sub(r"\[[^\]]*\]", "", reply)):
        return "retry_no_text"
    return "answer" if _cited(reply, n_chunks) else "retry_no_citation"


def _abstain(_: State) -> State:
    return {"answer": ABSTAIN_MESSAGE, "citations": [], "abstained": True}


def build_graph(
    retriever: Retriever,
    llm,
    threshold: float = DEFAULT_THRESHOLD,
    top_k: int = DEFAULT_TOP_K,
):
    def retrieve(state: State) -> State:
        return {"chunks": retriever.retrieve(state["question"], state["scope"], top_k)}

    def route(state: State) -> str:
        chunks = state["chunks"]
        return "generate" if chunks and chunks[0].score >= threshold else "abstain"

    def generate(state: State) -> State:
        chunks = state["chunks"]
        sources = "\n\n".join(
            f"[c{i}] ({c.title}, {c.locator})\n{c.text}"
            for i, c in enumerate(chunks, 1)
        )
        prompt = PROMPT.format(
            sentinel=NOT_IN_SOURCES, sources=sources, question=state["question"]
        )
        reply = llm.invoke(prompt).content.strip()
        verdict = _classify(reply, len(chunks))
        retried = verdict.startswith("retry")
        if retried:
            # One corrective retry; the instruction goes to the model only.
            fix = RETRY_NO_TEXT if verdict == "retry_no_text" else RETRY_NO_CITATION
            reply = llm.invoke(
                [("human", prompt), ("ai", reply), ("human", fix)]
            ).content.strip()
            verdict = _classify(reply, len(chunks))
        if verdict != "answer":
            return {**_abstain(state), "retried": retried}
        answer = reply
        cited = _cited(answer, len(chunks))
        citations = [
            {
                "id": f"c{i}",
                "document_id": chunks[i - 1].document_id,
                "title": chunks[i - 1].title,
                "filename": chunks[i - 1].filename,
                "locator": chunks[i - 1].locator,
                "text": chunks[i - 1].text,
            }
            for i in cited
        ]
        return {
            "answer": answer,
            "citations": citations,
            "abstained": False,
            "retried": retried,
        }

    g = StateGraph(State)
    g.add_node("retrieve", retrieve)
    g.add_node("generate", generate)
    g.add_node("abstain", _abstain)
    g.add_edge(START, "retrieve")
    g.add_conditional_edges("retrieve", route, ["generate", "abstain"])
    g.add_edge("generate", END)
    g.add_edge("abstain", END)
    return g.compile()
