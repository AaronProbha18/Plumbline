from typing import Annotated

from fastapi import APIRouter, Depends, Response

from plumbline.api.deps import (
    Cfg,
    Conn,
    Runner,
    get_llm,
    get_retriever,
)
from plumbline.features.unanswered import service
from plumbline.features.unanswered.schemas import (
    DismissRequest,
    RecheckAllRequest,
    RecheckAllResponse,
    RecheckResponse,
    UnansweredListResponse,
)

router = APIRouter()


@router.get(
    "/unanswered",
    response_model=UnansweredListResponse,
    response_model_exclude_unset=True,
)
def list_unanswered(
    conn: Conn, days: int | None = None, dismissed: bool = False
) -> dict:
    return service.list_groups(conn, days, dismissed)


@router.post(
    "/unanswered/recheck-all",
    status_code=202,
    response_model=RecheckAllResponse,
    response_model_exclude_unset=True,
)
def recheck_all_unanswered(
    request: RecheckAllRequest,
    conn: Conn,
    runner: Runner,
    response: Response,
) -> dict:
    job_id, created = service.start_recheck_all(conn, runner, request.days)
    if not created:
        response.status_code = 200  # the running job, not a new one
    return {"job_id": job_id}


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


@router.post(
    "/unanswered/{unanswered_id}/recheck",
    response_model=RecheckResponse,
    response_model_exclude_unset=True,
)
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
