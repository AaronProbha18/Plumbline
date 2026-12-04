from fastapi import APIRouter, Response

from plumbline.api.deps import (
    Conn,
)
from plumbline.features.collections import service
from plumbline.features.collections.schemas import (
    CollectionRequest,
    CollectionResponse,
)

router = APIRouter()


@router.get(
    "/collections",
    response_model=list[CollectionResponse],
    response_model_exclude_unset=True,
)
def list_collections(conn: Conn) -> list[dict]:
    return service.list_all(conn)


@router.post(
    "/collections",
    status_code=201,
    response_model=CollectionResponse,
    response_model_exclude_unset=True,
)
def create_collection(request: CollectionRequest, conn: Conn) -> dict:
    return service.create(conn, request.name)


@router.patch(
    "/collections/{collection_id}",
    response_model=CollectionResponse,
    response_model_exclude_unset=True,
)
def rename_collection(
    collection_id: str, request: CollectionRequest, conn: Conn
) -> dict:
    return service.rename(conn, collection_id, request.name)


@router.delete("/collections/{collection_id}", status_code=204)
def delete_collection(collection_id: str, conn: Conn) -> Response:
    service.delete(conn, collection_id)
    return Response(status_code=204)


@router.put("/collections/{collection_id}/documents/{document_id}", status_code=204)
def add_to_collection(collection_id: str, document_id: str, conn: Conn) -> Response:
    service.add_document(conn, collection_id, document_id)
    return Response(status_code=204)


@router.delete("/collections/{collection_id}/documents/{document_id}", status_code=204)
def remove_from_collection(
    collection_id: str, document_id: str, conn: Conn
) -> Response:
    service.remove_document(conn, collection_id, document_id)
    return Response(status_code=204)
