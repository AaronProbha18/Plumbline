from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel

from plumbline import conversations
from plumbline.api.deps import Conn

router = APIRouter()


class RenameRequest(BaseModel):
    title: str


@router.get("/conversations")
def list_conversations(conn: Conn) -> list[dict]:
    return conversations.list_all(conn)


@router.get("/conversations/{conversation_id}")
def get_conversation(conversation_id: str, conn: Conn) -> dict:
    conversation = conversations.get(conn, conversation_id)
    if conversation is None:
        raise HTTPException(404, "Conversation not found")
    return conversation


@router.patch("/conversations/{conversation_id}")
def rename_conversation(
    conversation_id: str, request: RenameRequest, conn: Conn
) -> dict:
    renamed = conversations.rename(conn, conversation_id, request.title)
    if renamed is None:
        raise HTTPException(404, "Conversation not found")
    return renamed


@router.delete("/conversations/{conversation_id}", status_code=204)
def delete_conversation(conversation_id: str, conn: Conn) -> Response:
    if not conversations.delete(conn, conversation_id):
        raise HTTPException(404, "Conversation not found")
    return Response(status_code=204)
