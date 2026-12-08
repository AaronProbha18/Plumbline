"""The Retriever over Postgres + pgvector: exact cosine top-k."""

import psycopg

from plumbline.core.retrieval import RetrievedChunk, Scope


class PgVectorRetriever:
    def __init__(self, conn: psycopg.Connection, embeddings):
        self.conn = conn
        self.embeddings = embeddings

    def retrieve(self, question: str, scope: Scope, top_k: int) -> list[RetrievedChunk]:
        """Top-k chunks; with `scope.collection_ids`, only from documents in those collections."""
        query = str(list(self.embeddings.embed_query(question)))
        where, args = "", ()
        if scope.collection_ids is not None:
            where = (
                " WHERE c.document_id IN (SELECT document_id FROM document_collections"
                " WHERE collection_id = ANY(%s))"
            )
            args = (list(scope.collection_ids),)
        rows = self.conn.execute(
            "SELECT c.id, d.public_id, d.title, c.locator, c.text,"
            " 1 - (c.embedding <=> %s::vector) AS score, d.filename"
            " FROM chunks c JOIN documents d ON d.id = c.document_id"
            + where
            + " ORDER BY c.embedding <=> %s::vector, c.id LIMIT %s",
            (query, *args, query, top_k),
        ).fetchall()
        return [RetrievedChunk(*row) for row in rows]
