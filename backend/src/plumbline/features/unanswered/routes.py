import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response

from plumbline import unanswered
from plumbline.api.deps import (
    Cfg,
    Conn,
    get_llm,
    get_retriever,
)

log = logging.getLogger(__name__)


router = APIRouter()


@router.get("/unanswered")
def list_unanswered(
    conn: Conn, days: int | None = None, dismissed: bool = False
) -> dict:
    if days not in (None, 7, 30, 90):
        raise HTTPException(422, "days must be 7, 30 or 90")
    return unanswered.list_groups(conn, days, dismissed)


@router.post("/unanswered/{unanswered_id}/dismiss", status_code=204)
def dismiss_unanswered(
    unanswered_id: str, conn: Conn, request: unanswered.DismissRequest | None = None
) -> Response:
    found = unanswered.dismiss(
        conn, unanswered_id, request or unanswered.DismissRequest()
    )
    if not found:
        raise HTTPException(404, "Not found")
    return Response(status_code=204)


@router.post("/unanswered/{unanswered_id}/restore", status_code=204)
def restore_unanswered(unanswered_id: str, conn: Conn) -> Response:
    if not unanswered.restore(conn, unanswered_id):
        raise HTTPException(404, "Not found")
    return Response(status_code=204)


@router.post("/unanswered/{unanswered_id}/recheck")
def recheck_unanswered(
    unanswered_id: str,
    conn: Conn,
    retriever: Annotated[object, Depends(get_retriever)],
    llm: Annotated[object, Depends(get_llm)],
    settings: Cfg,
) -> dict:
    try:
        result = unanswered.recheck(
            conn, unanswered_id, retriever, llm, settings.abstain_threshold
        )
    except Exception:
        log.exception("re-check failed")
        raise HTTPException(503, "Re-check failed") from None
    if result is None:
        raise HTTPException(404, "Not found")
    return result
