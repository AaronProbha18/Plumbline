"""One chat turn: the ordered stream events, with the rules of the turn."""

import logging
import re

from plumbline.answering.graph import build_graph
from plumbline.core.errors import NotFound
from plumbline.core.retrieval import Scope
from plumbline.features.chat.schemas import ChatRequest

log = logging.getLogger(__name__)


def _not_searched(n: int) -> str:
    if n == 1:
        return "1 document uses another embedding model and wasn't searched."
    return f"{n} documents use another embedding model and weren't searched."


def answer(
    request: ChatRequest, *, search, llm, recorder, scoper, left_out, threshold: float
) -> list[tuple[str, dict]]:
    """The (event, data) pairs of the stream, in order. Raises NotFound before anything runs.

    `left_out(scope)` counts the documents in scope that retrieval skipped because they
    use another embedding model. An abstention with any of those says so, and is not
    logged as unanswered: the question may be answerable once they are re-embedded."""
    if request.conversation_id and not recorder.resolve(request.conversation_id):
        raise NotFound("Conversation not found")
    scope = scoper(request.scope)
    if scope is not None and not scope["has_documents"]:
        return [
            ("scope_empty", {"message": "The selected collections have no documents."}),
            (
                "done",
                {"answer_id": None, "conversation_id": request.conversation_id},
            ),
        ]
    where = Scope() if scope is None else Scope(tuple(scope["pks"]))
    # Option A (design D8): run to completion first, so only verified answers stream.
    try:
        question = request.messages[-1].content
        result = build_graph(search, llm, threshold).invoke(
            {"question": question, "scope": where}
        )
        # An answer that can't be recorded can't be rated, so it is not streamed.
        if result["abstained"] and (skipped := left_out(where)):
            result["answer"] = _not_searched(skipped)
            result["not_searched"] = (
                skipped  # record_answer: not an unanswered question
            )
        elif scope is not None and result["abstained"]:
            names = ", ".join(s["name"] for s in scope["scope"])
            result["answer"] = f"I can't answer that from {names}."
        answer_id, conversation_id = recorder(
            question,
            result,
            threshold,
            request.conversation_id,
            None if scope is None else scope["scope"],
        )
    except Exception:
        log.exception("answer generation failed")
        return [("error", {"message": "answer generation failed"})]
    if result["abstained"]:
        events = [("abstain", {"message": result["answer"]})]
    else:
        events = [
            ("delta", {"text": t}) for t in re.findall(r"\S+\s*", result["answer"])
        ]
        public = [
            {k: v for k, v in c.items() if k != "filename"} for c in result["citations"]
        ]
        events.append(("citations", {"citations": public}))
    events.append(
        ("done", {"answer_id": answer_id, "conversation_id": conversation_id})
    )
    return events
