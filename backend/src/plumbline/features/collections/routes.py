from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel

from plumbline import collections
from plumbline.api.deps import (
    Conn,
)

router = APIRouter()


class CollectionRequest(BaseModel):
    name: str


@router.get("/collections")
def list_collections(conn: Conn) -> list[dict]:
    return collections.list_all(conn)


@router.post("/collections", status_code=201)
def create_collection(request: CollectionRequest, conn: Conn) -> dict:
    return collections.create(conn, request.name)


@router.patch("/collections/{collection_id}")
def rename_collection(
    collection_id: str, request: CollectionRequest, conn: Conn
) -> dict:
    renamed = collections.rename(conn, collection_id, request.name)
    if renamed is None:
        raise HTTPException(404, "Collection not found")
    return renamed


@router.delete("/collections/{collection_id}", status_code=204)
def delete_collection(collection_id: str, conn: Conn) -> Response:
    if not collections.delete(conn, collection_id):
        raise HTTPException(404, "Collection not found")
    return Response(status_code=204)


@router.put("/collections/{collection_id}/documents/{document_id}", status_code=204)
def add_to_collection(collection_id: str, document_id: str, conn: Conn) -> Response:
    if not collections.add_document(conn, collection_id, document_id):
        raise HTTPException(404, "Not found")
    return Response(status_code=204)


@router.delete("/collections/{collection_id}/documents/{document_id}", status_code=204)
def remove_from_collection(
    collection_id: str, document_id: str, conn: Conn
) -> Response:
    if not collections.remove_document(conn, collection_id, document_id):
        raise HTTPException(404, "Not found")
    return Response(status_code=204)
