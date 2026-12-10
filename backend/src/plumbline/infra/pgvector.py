"""The Retriever over Postgres + pgvector: exact cosine top-k."""

import psycopg

from plumbline.core.retrieval import RetrievedChunk, Scope


class PgVectorRetriever:
    def __init__(self, conn: psycopg.Connection, embeddings, *, model: str | None):
        self.conn = conn
        self.embeddings = embeddings
        self.model = model

    def retrieve(self, question: str, scope: Scope, top_k: int) -> list[RetrievedChunk]:
        """Top-k chunks, only from documents recorded under `model` or under none yet
        (a query vector is only comparable with vectors of the same model; documents
        from before the model was recorded are taken to be on it; `model` None, no model
        configured, filters nothing). With `scope.collection_ids`, only from documents in those
        collections."""
        query = str(list(self.embeddings.embed_query(question)))
        conditions, args = [], ()
        if self.model is not None:
            conditions.append("(d.embedding_model = %s OR d.embedding_model IS NULL)")
            args += (self.model,)
        if scope.collection_ids is not None:
            conditions.append(
                "c.document_id IN (SELECT document_id FROM document_collections"
                " WHERE collection_id = ANY(%s))"
            )
            args += (list(scope.collection_ids),)
        where = " WHERE " + " AND ".join(conditions) if conditions else ""
        rows = self.conn.execute(
            "SELECT c.id, d.public_id, d.title, c.locator, c.text,"
            " 1 - (c.embedding <=> %s::vector) AS score, d.filename"
            " FROM chunks c JOIN documents d ON d.id = c.document_id"
            + where
            + " ORDER BY c.embedding <=> %s::vector, c.id LIMIT %s",
            (query, *args, query, top_k),
        ).fetchall()
        return [RetrievedChunk(*row) for row in rows]
