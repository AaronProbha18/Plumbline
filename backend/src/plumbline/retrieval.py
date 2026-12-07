"""Exact cosine top-k search over stored chunks."""

from dataclasses import dataclass

import psycopg

# Chunks retrieved per question, the one value for answering (graph), the eval runner
# and the starter-question check (which create_app() gives it).
DEFAULT_TOP_K = 5


@dataclass(frozen=True)
class RetrievedChunk:
    chunk_id: int  # internal; never sent to clients
    document_id: str  # public doc_<ULID>
    title: str
    locator: str
    text: str
    score: float  # cosine similarity, higher is closer
    filename: str = ""  # internal; recorded with answers, never sent to clients


def retrieve(
    conn: psycopg.Connection,
    embeddings,
    question: str,
    top_k: int = DEFAULT_TOP_K,
    collection_ids: list[int] | None = None,
):
    """Top-k chunks; with `collection_ids`, only from documents in those collections."""
    query = str(list(embeddings.embed_query(question)))
    scope, args = "", ()
    if collection_ids is not None:
        scope = (
            " WHERE c.document_id IN (SELECT document_id FROM document_collections"
            " WHERE collection_id = ANY(%s))"
        )
        args = (collection_ids,)
    rows = conn.execute(
        "SELECT c.id, d.public_id, d.title, c.locator, c.text,"
        " 1 - (c.embedding <=> %s::vector) AS score, d.filename"
        " FROM chunks c JOIN documents d ON d.id = c.document_id"
        + scope
        + " ORDER BY c.embedding <=> %s::vector, c.id LIMIT %s",
        (query, *args, query, top_k),
    ).fetchall()
    return [RetrievedChunk(*row) for row in rows]
