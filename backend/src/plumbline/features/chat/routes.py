import json
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from plumbline.api.deps import (
    Cfg,
    get_left_out,
    get_llm,
    get_recorder,
    get_retriever,
    get_scoper,
)
from plumbline.features.chat import service
from plumbline.features.chat.schemas import ChatRequest

router = APIRouter()


def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


@router.post("/chat")
def chat(
    request: ChatRequest,
    retriever: Annotated[object, Depends(get_retriever)],
    llm: Annotated[object, Depends(get_llm)],
    recorder: Annotated[object, Depends(get_recorder)],
    scoper: Annotated[object, Depends(get_scoper)],
    left_out: Annotated[object, Depends(get_left_out)],
    settings: Cfg,
) -> StreamingResponse:
    events = service.answer(
        request,
        search=retriever,
        llm=llm,
        recorder=recorder,
        scoper=scoper,
        left_out=left_out,
        threshold=settings.abstain_threshold,
    )
    return StreamingResponse(
        iter(_sse(e, d) for e, d in events), media_type="text/event-stream"
    )
