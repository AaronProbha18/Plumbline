from fastapi import APIRouter, Response

from plumbline.api.deps import Conn
from plumbline.features.conversations import service
from plumbline.features.conversations.schemas import (
    ConversationResponse,
    ConversationSummaryResponse,
    RenameRequest,
)

router = APIRouter()


@router.get(
    "/conversations",
    response_model=list[ConversationSummaryResponse],
    response_model_exclude_unset=True,
)
def list_conversations(conn: Conn) -> list[dict]:
    return service.list_all(conn)


@router.get(
    "/conversations/{conversation_id}",
    response_model=ConversationResponse,
    response_model_exclude_unset=True,
)
def get_conversation(conversation_id: str, conn: Conn) -> dict:
    return service.get(conn, conversation_id)


@router.patch(
    "/conversations/{conversation_id}",
    response_model=ConversationSummaryResponse,
    response_model_exclude_unset=True,
)
def rename_conversation(
    conversation_id: str, request: RenameRequest, conn: Conn
) -> dict:
    return service.rename(conn, conversation_id, request.title)


@router.delete("/conversations/{conversation_id}", status_code=204)
def delete_conversation(conversation_id: str, conn: Conn) -> Response:
    service.delete(conn, conversation_id)
    return Response(status_code=204)
