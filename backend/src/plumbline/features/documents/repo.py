"""Plain SQL for documents: one function per query, public-id rows."""

from dataclasses import dataclass
from datetime import datetime

import psycopg


@dataclass(frozen=True)
class DocumentRow:
    public_id: str
    title: str
    connector: str
    created_at: datetime


def list_documents(conn: psycopg.Connection) -> list[DocumentRow]:
    """Every document, newest first."""
    return [
        DocumentRow(*r)
        for r in conn.execute(
            "SELECT public_id, title, connector, created_at FROM documents"
            " ORDER BY created_at DESC, id DESC"
        ).fetchall()
    ]


def count_unrecorded(conn: psycopg.Connection) -> int:
    """Documents with no recorded embedding model."""
    return conn.execute(
        "SELECT count(*) FROM documents WHERE embedding_model IS NULL"
    ).fetchone()[0]


def fill_unrecorded_model(conn: psycopg.Connection, model: str) -> int:
    """Record `model` on every document that has none. Returns how many were set."""
    return conn.execute(
        "UPDATE documents SET embedding_model = %s WHERE embedding_model IS NULL",
        (model,),
    ).rowcount


def delete_document(conn: psycopg.Connection, public_id: str) -> bool:
    """Delete by public id; chunks go via ON DELETE CASCADE. False if absent."""
    return (
        conn.execute(
            "DELETE FROM documents WHERE public_id = %s", (public_id,)
        ).rowcount
        > 0
    )
