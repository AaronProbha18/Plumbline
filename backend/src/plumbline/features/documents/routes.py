import os
from dataclasses import asdict
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, Form, HTTPException, Response, UploadFile

from plumbline import collections
from plumbline.api.deps import (
    Conn,
    get_connectors,
    get_embeddings,
)
from plumbline.connectors import FileConnector, ParseError
from plumbline.ingestion import UnsupportedFileType, delete_document, ingest

router = APIRouter()


@router.post("/documents", status_code=201)
def upload_document(
    file: UploadFile,
    response: Response,
    conn: Conn,
    connectors: Annotated[dict[str, FileConnector], Depends(get_connectors)],
    embeddings: Annotated[object, Depends(get_embeddings)],
    collection_id: Annotated[str | None, Form()] = None,
) -> dict:
    if collection_id and not collections.exists(conn, collection_id):
        raise HTTPException(404, "Collection not found")
    result = ingest(conn, file.file.read(), file.filename or "", connectors, embeddings)
    if collection_id:
        collections.add_document(conn, collection_id, result.document_id)
    if not result.created:
        response.status_code = 200
    return asdict(result)


@router.post("/documents/samples")
def index_samples(
    conn: Conn,
    connectors: Annotated[dict[str, FileConnector], Depends(get_connectors)],
    embeddings: Annotated[object, Depends(get_embeddings)],
) -> dict:
    default = Path(__file__).parents[4].parent / "evals/connectors/pdf/corpus"
    directory = Path(os.environ.get("PLUMBLINE_SAMPLES_DIR", default))
    if not directory.is_dir():
        raise HTTPException(404, f"samples directory not found: {directory}")
    indexed, failed = [], []
    for path in sorted(p for p in directory.iterdir() if p.is_file()):
        try:
            result = ingest(conn, path.read_bytes(), path.name, connectors, embeddings)
        except (UnsupportedFileType, ParseError) as exc:
            failed.append({"filename": path.name, "reason": str(exc)})
        else:
            indexed.append({"filename": path.name, **asdict(result)})
    return {"indexed": indexed, "failed": failed}


@router.get("/documents")
def list_documents(conn: Conn) -> list[dict]:
    rows = conn.execute(
        "SELECT public_id, title, connector, created_at FROM documents"
        " ORDER BY created_at DESC, id DESC"
    ).fetchall()
    member_of = collections.of_documents(conn)
    return [
        {
            "document_id": r[0],
            "title": r[1],
            "connector": r[2],
            "created_at": r[3],
            "collections": member_of.get(r[0], []),
        }
        for r in rows
    ]


@router.delete("/documents/{document_id}", status_code=204)
def remove_document(document_id: str, conn: Conn) -> Response:
    if not delete_document(conn, document_id):
        raise HTTPException(404, "Document not found")
    return Response(status_code=204)
