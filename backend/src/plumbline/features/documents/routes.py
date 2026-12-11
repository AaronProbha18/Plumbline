from typing import Annotated, Any

from fastapi import APIRouter, Depends, Form, Response, UploadFile

from plumbline.api.deps import (
    Cfg,
    Conn,
    Runner,
    get_connectors,
    get_embeddings,
)
from plumbline.features.documents import service
from plumbline.features.documents.schemas import (
    DocumentResponse,
    ReEmbedResponse,
    SamplesResponse,
    UploadResponse,
)

router = APIRouter()


@router.post(
    "/documents",
    status_code=201,
    response_model=UploadResponse,
    response_model_exclude_unset=True,
)
def upload_document(
    file: UploadFile,
    response: Response,
    conn: Conn,
    connectors: Annotated[dict[str, Any], Depends(get_connectors)],
    embeddings: Annotated[object, Depends(get_embeddings)],
    settings: Cfg,
    runner: Runner,
    collection_id: Annotated[str | None, Form()] = None,
) -> dict:
    result = service.upload(
        conn,
        file.file.read(),
        file.filename or "",
        connectors,
        embeddings,
        settings.embeddings,
        runner,
        collection_id,
    )
    if not result["created"]:
        response.status_code = 200
    return result


@router.post(
    "/documents/samples",
    response_model=SamplesResponse,
    response_model_exclude_unset=True,
)
def index_samples(
    conn: Conn,
    connectors: Annotated[dict[str, Any], Depends(get_connectors)],
    embeddings: Annotated[object, Depends(get_embeddings)],
    settings: Cfg,
    runner: Runner,
) -> dict:
    return service.index_samples(
        conn,
        settings.samples_dir,
        connectors,
        embeddings,
        settings.embeddings,
        runner,
    )


@router.post(
    "/documents/re-embed",
    status_code=202,
    response_model=ReEmbedResponse,
    response_model_exclude_unset=True,
)
def re_embed_documents(
    conn: Conn,
    embeddings: Annotated[object, Depends(get_embeddings)],
    runner: Runner,
    settings: Cfg,
    response: Response,
) -> dict:
    job_id, created = service.start_re_embed(
        conn, runner, embeddings, settings.embeddings
    )
    if not created:
        response.status_code = 200  # the running job, not a new one
    return {"job_id": job_id}


@router.get(
    "/documents",
    response_model=list[DocumentResponse],
    response_model_exclude_unset=True,
)
def list_documents(conn: Conn) -> list[dict]:
    return service.list_documents(conn)


@router.delete("/documents/{document_id}", status_code=204)
def remove_document(document_id: str, conn: Conn) -> Response:
    service.delete(conn, document_id)
    return Response(status_code=204)
