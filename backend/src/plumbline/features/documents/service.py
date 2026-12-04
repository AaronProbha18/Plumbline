"""Documents: upload, sample indexing, listing and deletion."""

import logging
from dataclasses import asdict
from pathlib import Path
from typing import Any

import psycopg

import plumbline.features.collections.service as collections_service
from plumbline.connectors import ParseError
from plumbline.core.errors import NotFound, safe_parse_message
from plumbline.features.documents import repo
from plumbline.ingestion import UnsupportedFileType, ingest

log = logging.getLogger(__name__)


def upload(
    conn: psycopg.Connection,
    data: bytes,
    filename: str,
    connectors: dict[str, Any],
    embeddings: object,
    collection_id: str | None = None,
) -> dict:
    """Ingest the file and add it to the collection, if one is given. The collection
    is checked first, so nothing is stored for an unknown one. Raises NotFound.

    Returns the `IngestResult` as a dict. The pipeline commits on its own, so a
    failure while adding to the collection leaves the document stored.
    """
    if collection_id and not collections_service.exists(conn, collection_id):
        raise NotFound("Collection not found")
    result = ingest(conn, data, filename, connectors, embeddings)
    if collection_id:
        collections_service.add_document(conn, collection_id, result.document_id)
    return asdict(result)


def index_samples(
    conn: psycopg.Connection,
    directory: Path,
    connectors: dict[str, Any],
    embeddings: object,
) -> dict:
    """Ingest every file in `directory`, sorted by name. `{"indexed", "failed"}`: a
    file with an unsupported type or that cannot be parsed goes into `failed` with its
    reason. Raises NotFound if the directory is missing."""
    if not directory.is_dir():
        log.warning("samples directory not found: %s", directory)
        raise NotFound("samples directory not found")
    indexed, failed = [], []
    for path in sorted(p for p in directory.iterdir() if p.is_file()):
        try:
            result = ingest(conn, path.read_bytes(), path.name, connectors, embeddings)
        except (UnsupportedFileType, ParseError) as exc:
            log.warning("sample %s failed: %s", path.name, exc, exc_info=exc)
            failed.append({"filename": path.name, "reason": safe_parse_message(exc)})
        else:
            indexed.append({"filename": path.name, **asdict(result)})
    return {"indexed": indexed, "failed": failed}


def list_documents(conn: psycopg.Connection) -> list[dict]:
    """Documents newest first, each with the collections it is in (`[]` for none)."""
    rows = repo.list_documents(conn)
    member_of = collections_service.of_documents(conn)
    return [
        {
            "document_id": r.public_id,
            "title": r.title,
            "connector": r.connector,
            "created_at": r.created_at,
            "collections": member_of.get(r.public_id, []),
        }
        for r in rows
    ]


def delete(conn: psycopg.Connection, public_id: str) -> None:
    """Delete the document and its chunks. Raises NotFound."""
    if not repo.delete_document(conn, public_id):
        raise NotFound("Document not found")
