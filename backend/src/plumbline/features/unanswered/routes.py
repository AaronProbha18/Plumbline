from typing import Annotated

from fastapi import APIRouter, Depends, Response

from plumbline.api.deps import (
    Cfg,
    Conn,
    get_llm,
    get_retriever,
)
from plumbline.features.unanswered import service
from plumbline.features.unanswered.schemas import DismissRequest

router = APIRouter()


@router.get("/unanswered")
def list_unanswered(
    conn: Conn, days: int | None = None, dismissed: bool = False
) -> dict:
    return service.list_groups(conn, days, dismissed)


@router.post("/unanswered/{unanswered_id}/dismiss", status_code=204)
def dismiss_unanswered(
    unanswered_id: str, conn: Conn, request: DismissRequest | None = None
) -> Response:
    service.dismiss(conn, unanswered_id, request or DismissRequest())
    return Response(status_code=204)


@router.post("/unanswered/{unanswered_id}/restore", status_code=204)
def restore_unanswered(unanswered_id: str, conn: Conn) -> Response:
    service.restore(conn, unanswered_id)
    return Response(status_code=204)


@router.post("/unanswered/{unanswered_id}/recheck")
def recheck_unanswered(
    unanswered_id: str,
    conn: Conn,
    retriever: Annotated[object, Depends(get_retriever)],
    llm: Annotated[object, Depends(get_llm)],
    settings: Cfg,
) -> dict:
    return service.recheck(
        conn, unanswered_id, retriever, llm, settings.abstain_threshold
    )
