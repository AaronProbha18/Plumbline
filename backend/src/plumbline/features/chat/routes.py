import json
import logging
import re
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, field_validator

from plumbline.api.deps import (
    abstain_threshold,
    get_llm,
    get_recorder,
    get_retriever,
    get_scoper,
)
from plumbline.graph import build_graph

log = logging.getLogger(__name__)
router = APIRouter()


class Message(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    messages: list[Message]
    conversation_id: str | None = None
    scope: list[str] | None = None  # col_ public ids; None or [] = All documents

    @field_validator("messages")
    @classmethod
    def last_is_user_question(cls, messages: list[Message]) -> list[Message]:
        if (
            not messages
            or messages[-1].role != "user"
            or not messages[-1].content.strip()
        ):
            raise ValueError("last message must be a non-empty user message")
        return messages


def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


@router.post("/chat")
def chat(
    request: ChatRequest,
    retriever: Annotated[object, Depends(get_retriever)],
    llm: Annotated[object, Depends(get_llm)],
    recorder: Annotated[object, Depends(get_recorder)],
    scoper: Annotated[object, Depends(get_scoper)],
) -> StreamingResponse:
    if request.conversation_id and not recorder.resolve(request.conversation_id):
        raise HTTPException(404, "Conversation not found")
    scope = scoper(request.scope)
    if scope is not None and not scope["has_documents"]:
        events = [
            _sse(
                "scope_empty",
                {"message": "The selected collections have no documents."},
            ),
            _sse(
                "done",
                {"answer_id": None, "conversation_id": request.conversation_id},
            ),
        ]
        return StreamingResponse(iter(events), media_type="text/event-stream")
    search = retriever if scope is None else lambda q, k: retriever(q, k, scope["pks"])
    threshold = abstain_threshold()
    # Option A (design D8): run to completion first, so only verified answers stream.
    try:
        question = request.messages[-1].content
        result = build_graph(search, llm, threshold).invoke({"question": question})
        # An answer that can't be recorded can't be rated, so it is not streamed.
        if scope is not None and result["abstained"]:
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
        events = [_sse("error", {"message": "answer generation failed"})]
    else:
        if result["abstained"]:
            events = [_sse("abstain", {"message": result["answer"]})]
        else:
            events = [
                _sse("delta", {"text": t})
                for t in re.findall(r"\S+\s*", result["answer"])
            ]
            public = [
                {k: v for k, v in c.items() if k != "filename"}
                for c in result["citations"]
            ]
            events.append(_sse("citations", {"citations": public}))
        events.append(
            _sse("done", {"answer_id": answer_id, "conversation_id": conversation_id})
        )
    return StreamingResponse(iter(events), media_type="text/event-stream")
