from fastapi import APIRouter

from plumbline.api.deps import Conn
from plumbline.features.data import service
from plumbline.features.data.schemas import (
    DeleteEverythingRequest,
    DeleteEverythingResponse,
)

router = APIRouter()


@router.post(
    "/data/delete-everything",
    response_model=DeleteEverythingResponse,
    response_model_exclude_unset=True,
)
def delete_everything(request: DeleteEverythingRequest, conn: Conn) -> dict:
    return service.delete_everything(conn, request.confirm, request.include_documents)
