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


def count_not_on_model(
    conn: psycopg.Connection,
    model: str,
    collection_ids: tuple[int, ...] | None = None,
    *,
    unknown_counts: bool = True,
) -> int:
    """Documents not recorded under `model`. `unknown_counts` says whether documents
    with no model recorded count (the status: they are still to be re-embedded) or not
    (retrieval searches them, so they are not left out). With `collection_ids`, only
    those in one of the collections."""
    differs = "IS DISTINCT FROM" if unknown_counts else "<>"
    where, args = "", (model,)
    if collection_ids is not None:
        where = (
            " AND id IN (SELECT document_id FROM document_collections"
            " WHERE collection_id = ANY(%s))"
        )
        args += (list(collection_ids),)
    return conn.execute(
        f"SELECT count(*) FROM documents WHERE embedding_model {differs} %s" + where,
        args,
    ).fetchone()[0]


def active_re_embed_job(conn: psycopg.Connection) -> str | None:
    """Public id of the queued or running `re_embed` job, if any."""
    row = conn.execute(
        "SELECT public_id FROM jobs"
        " WHERE kind = 're_embed' AND state IN ('queued', 'running')"
    ).fetchone()
    return row[0] if row else None


def fill_unrecorded_model(conn: psycopg.Connection, model: str) -> int:
    """Record `model` on every document that has none. Returns how many were set."""
    return conn.execute(
        "UPDATE documents SET embedding_model = %s WHERE embedding_model IS NULL",
        (model,),
    ).rowcount


@dataclass(frozen=True)
class PendingDocument:
    pk: int
    public_id: str
    remaining: int  # not on the model yet, this one included, skipped ones left out


def next_pending(
    conn: psycopg.Connection, model: str, skip: list[int]
) -> PendingDocument | None:
    """The lowest-id document not recorded under `model` (NULL included), leaving out
    the ids in `skip`."""
    row = conn.execute(
        "SELECT id, public_id, count(*) OVER () FROM documents"
        " WHERE embedding_model IS DISTINCT FROM %s AND id <> ALL(%s)"
        " ORDER BY id LIMIT 1",
        (model, skip),
    ).fetchone()
    return PendingDocument(*row) if row else None


def chunk_texts(conn: psycopg.Connection, document_pk: int) -> list[tuple[int, str]]:
    """`(chunk id, text)` of a document, in reading order."""
    return conn.execute(
        "SELECT id, text FROM chunks WHERE document_id = %s ORDER BY ordinal",
        (document_pk,),
    ).fetchall()


def set_embedding_model(conn: psycopg.Connection, document_pk: int, model: str) -> bool:
    """Record `model` on the document. False if it no longer exists."""
    return (
        conn.execute(
            "UPDATE documents SET embedding_model = %s WHERE id = %s",
            (model, document_pk),
        ).rowcount
        > 0
    )


def set_vectors(
    conn: psycopg.Connection, chunk_ids: list[int], vectors: list[list[float]]
) -> None:
    """Replace each chunk's vector in place; the chunk ids stay."""
    with conn.cursor() as cur:
        cur.executemany(
            "UPDATE chunks SET embedding = %s::vector WHERE id = %s",
            [(str(list(v)), i) for i, v in zip(chunk_ids, vectors, strict=True)],
        )


def column_dimension(conn: psycopg.Connection) -> int:
    """The dimension of `chunks.embedding`, read from the catalogue (pgvector's type
    modifier). Needs no rows."""
    return conn.execute(
        "SELECT atttypmod FROM pg_attribute"
        " WHERE attrelid = 'chunks'::regclass AND attname = 'embedding'"
    ).fetchone()[0]


def clear_saved_passages(conn: psycopg.Connection, public_id: str) -> None:
    """Remove `text` from every saved citation of this document; the rest stays, in order."""
    conn.execute(
        """
        UPDATE answers
        SET citations = (
          SELECT jsonb_agg(
            CASE WHEN e->>'document_id' = %(doc)s THEN e - 'text' ELSE e END
            ORDER BY n)
          FROM jsonb_array_elements(citations) WITH ORDINALITY AS t(e, n)
        )
        WHERE citations @> jsonb_build_array(jsonb_build_object('document_id', %(doc)s::text))
        """,
        {"doc": public_id},
    )


def delete_document(conn: psycopg.Connection, public_id: str) -> bool:
    """Delete by public id; chunks go via ON DELETE CASCADE. False if absent."""
    return (
        conn.execute(
            "DELETE FROM documents WHERE public_id = %s", (public_id,)
        ).rowcount
        > 0
    )
