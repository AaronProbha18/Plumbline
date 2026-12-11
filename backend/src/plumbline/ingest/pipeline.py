"""Ingest one file: hash -> dedupe -> parse -> chunk -> embed -> atomic insert."""

import hashlib
from dataclasses import dataclass
from pathlib import Path

import psycopg
from psycopg import errors

from plumbline.connectors.contract import FileConnector
from plumbline.core.errors import EmbeddingModelMismatch, Unsupported
from plumbline.core.ids import new_public_id
from plumbline.ingest.chunking import chunk


class UnsupportedFileType(Unsupported):
    """No registered connector handles this file's extension."""


@dataclass(frozen=True)
class IngestResult:
    document_id: str
    title: str
    connector: str
    chunks: int
    created: bool


def new_document_id() -> str:
    return new_public_id("doc")


def _existing(conn: psycopg.Connection, content_hash: str) -> IngestResult | None:
    row = conn.execute(
        "SELECT d.public_id, d.title, d.connector, count(c.id)"
        " FROM documents d LEFT JOIN chunks c ON c.document_id = d.id"
        " WHERE d.content_hash = %s GROUP BY d.id",
        (content_hash,),
    ).fetchone()
    return IngestResult(*row, created=False) if row else None


def indexed_models(conn: psycopg.Connection) -> list[str]:
    """The distinct embedding models recorded on documents, sorted. NULL (unknown) is left out."""
    return [
        m
        for (m,) in conn.execute(
            "SELECT DISTINCT embedding_model FROM documents"
            " WHERE embedding_model IS NOT NULL ORDER BY embedding_model"
        )
    ]


def active_re_embed_job(conn: psycopg.Connection) -> tuple[str, int, int] | None:
    """`(public id, done, total)` of the queued or running `re_embed` job, if any.
    Lives here, not in the documents repo: `ingest` may import only core and connectors."""
    return conn.execute(
        "SELECT public_id, done, total FROM jobs"
        " WHERE kind = 're_embed' AND state IN ('queued', 'running')"
    ).fetchone()


def is_mismatch(indexed: list[str], configured: str) -> bool:
    """The one mismatch rule: any recorded model differs from the configured one, as exact
    strings. An empty list (no documents, or all unknown) is never a mismatch."""
    return any(m != configured for m in indexed)


def ingest(
    conn: psycopg.Connection,
    data: bytes,
    filename: str,
    connectors: dict[str, FileConnector],
    embeddings,
    embedding_model: str | None,
) -> IngestResult:
    """`embedding_model` is the configured id, recorded on the document. None means none
    is configured: nothing is checked and the document records NULL (unknown). Raises
    EmbeddingModelMismatch before parsing or embedding when documents were indexed with
    another model; while a re-embed job is active the message says so, with its progress."""
    content_hash = hashlib.sha256(data).hexdigest()
    if existing := _existing(conn, content_hash):
        return existing

    suffix = Path(filename).suffix.lower()
    connector = next((c for c in connectors.values() if suffix in c.extensions), None)
    if connector is None:
        supported = sorted(e for c in connectors.values() for e in c.extensions)
        raise UnsupportedFileType(
            f"unsupported file type {suffix or '(none)'!r}; supported: {', '.join(supported)}"
        )

    if embedding_model and is_mismatch(
        indexed := indexed_models(conn), embedding_model
    ):
        if job := active_re_embed_job(conn):
            raise EmbeddingModelMismatch(
                "Re-embedding is in progress"
                + (f" ({job[1]} of {job[2]})" if job[2] else "")
                + ". Upload again when it finishes."
            )
        raise EmbeddingModelMismatch(
            f"Documents are indexed with {', '.join(indexed)}, but PLUMBLINE_EMBEDDINGS is"
            f" {embedding_model}. Switch PLUMBLINE_EMBEDDINGS back to the indexed model,"
            " or delete the documents and upload them again."
        )

    doc = connector.parse(data, filename)
    chunks = chunk(doc)
    # Embed before any write: a provider failure must leave nothing stored.
    vectors = embeddings.embed_documents([c.text for c in chunks])

    document_id = new_document_id()
    try:
        with conn.transaction():
            (doc_pk,) = conn.execute(
                "INSERT INTO documents"
                " (public_id, content_hash, title, filename, connector, embedding_model)"
                " VALUES (%s, %s, %s, %s, %s, %s) RETURNING id",
                (
                    document_id,
                    content_hash,
                    doc.title,
                    filename,
                    connector.name,
                    embedding_model,
                ),
            ).fetchone()
            with conn.cursor() as cur:
                cur.executemany(
                    "INSERT INTO chunks (document_id, ordinal, text, locator, embedding)"
                    " VALUES (%s, %s, %s, %s, %s::vector)",
                    [
                        (doc_pk, c.ordinal, c.text, c.locator, str(list(v)))
                        for c, v in zip(chunks, vectors, strict=True)
                    ],
                )
    except errors.UniqueViolation:
        # A concurrent upload of the same bytes won the race; return its document.
        if existing := _existing(conn, content_hash):
            return existing
        raise
    return IngestResult(
        document_id, doc.title, connector.name, len(chunks), created=True
    )
