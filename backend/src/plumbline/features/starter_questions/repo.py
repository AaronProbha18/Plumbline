"""Plain SQL for starter questions: one function per query."""

from dataclasses import dataclass

import psycopg


@dataclass(frozen=True)
class Pending:
    pk: int  # internal; never leaves the backend
    remaining: int  # unprocessed documents, this one included


@dataclass(frozen=True)
class Chunk:
    id: int  # internal
    text: str


def next_unprocessed(
    conn: psycopg.Connection, skip: list[int] | None = None
) -> Pending | None:
    """The newest unprocessed document, and how many there are. Unprocessed means no
    run row, or a row with `processed_at` NULL (failed attempts only). `skip` holds
    document ids to leave out, and from the count."""
    row = conn.execute(
        "SELECT d.id, count(*) OVER () FROM documents d"
        " WHERE NOT EXISTS (SELECT 1 FROM starter_question_runs r"
        " WHERE r.document_id = d.id AND r.processed_at IS NOT NULL)"
        " AND d.id <> ALL(%s::bigint[])"
        " ORDER BY d.created_at DESC, d.id DESC LIMIT 1",
        (skip or [],),
    ).fetchone()
    return Pending(*row) if row else None


def chunk_count(conn: psycopg.Connection, document_pk: int) -> int:
    return conn.execute(
        "SELECT count(*) FROM chunks WHERE document_id = %s", (document_pk,)
    ).fetchone()[0]


def chunks_at(
    conn: psycopg.Connection, document_pk: int, positions: list[int]
) -> list[Chunk]:
    """The chunks at these 0-based positions in `ordinal` order, in position order."""
    rows = conn.execute(
        "SELECT id, text FROM (SELECT id, text,"
        " row_number() OVER (ORDER BY ordinal) - 1 AS pos"
        " FROM chunks WHERE document_id = %s) t WHERE pos = ANY(%s) ORDER BY pos",
        (document_pk, positions),
    ).fetchall()
    return [Chunk(*r) for r in rows]


def lock_document(conn: psycopg.Connection, document_pk: int) -> bool:
    """Hold the document row until the transaction ends, so a delete waits for it.
    False when the document is gone. Call inside a transaction."""
    return (
        conn.execute(
            "SELECT 1 FROM documents WHERE id = %s FOR SHARE", (document_pk,)
        ).fetchone()
        is not None
    )


def insert_question(
    conn: psycopg.Connection, document_pk: int, chunk_id: int, question: str
) -> None:
    conn.execute(
        "INSERT INTO starter_questions (document_id, chunk_id, question)"
        " VALUES (%s, %s, %s)",
        (document_pk, chunk_id, question),
    )


def mark_processed(
    conn: psycopg.Connection, document_pk: int, generated: int, kept: int
) -> None:
    """Write the run row as processed; keeps `failed_attempts` of an earlier failure."""
    conn.execute(
        "INSERT INTO starter_question_runs (document_id, processed_at, generated, kept)"
        " VALUES (%s, now(), %s, %s)"
        " ON CONFLICT (document_id) DO UPDATE SET"
        " processed_at = now(), generated = EXCLUDED.generated, kept = EXCLUDED.kept",
        (document_pk, generated, kept),
    )


def record_failure(conn: psycopg.Connection, document_pk: int, limit: int) -> int:
    """Count one failed attempt, creating the row if needed; the `limit`-th failure
    also sets `processed_at` (generated and kept stay 0). Returns the new count.
    Call inside a transaction, with the document locked."""
    return conn.execute(
        "INSERT INTO starter_question_runs (document_id, failed_attempts)"
        " VALUES (%s, 1)"
        " ON CONFLICT (document_id) DO UPDATE SET"
        " failed_attempts = starter_question_runs.failed_attempts + 1,"
        " processed_at = CASE WHEN starter_question_runs.failed_attempts + 1 >= %s"
        " THEN now() ELSE starter_question_runs.processed_at END"
        " RETURNING failed_attempts",
        (document_pk, limit),
    ).fetchone()[0]


@dataclass(frozen=True)
class Served:
    question: str
    document_public_id: str
    document_title: str


def pick(
    conn: psycopg.Connection, limit: int, collection_ids: list[int] | None
) -> list[Served]:
    """One random question for each document that has any, newest documents first, at
    most `limit`. With `collection_ids`, only documents in one of those collections."""
    scope, args = "", ()
    if collection_ids is not None:
        scope = (
            " WHERE d.id IN (SELECT document_id FROM document_collections"
            " WHERE collection_id = ANY(%s))"
        )
        args = (collection_ids,)
    rows = conn.execute(
        "SELECT question, public_id, title FROM ("
        " SELECT DISTINCT ON (d.id) q.question, d.public_id, d.title, d.created_at, d.id"
        " FROM starter_questions q JOIN documents d ON d.id = q.document_id"
        + scope
        + " ORDER BY d.id, random()) one_each"
        " ORDER BY created_at DESC, id DESC LIMIT %s",
        (*args, limit),
    ).fetchall()
    return [Served(*r) for r in rows]
