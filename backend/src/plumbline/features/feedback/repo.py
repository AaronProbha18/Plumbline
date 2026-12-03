"""Plain SQL for answers and feedback: one function per query."""

from dataclasses import dataclass

import psycopg


@dataclass(frozen=True)
class FeedbackRow:
    public_id: str
    question: str
    answer: str
    abstained: bool
    citations: list[dict]
    chat_model: str
    embedding_model: str
    abstain_threshold: float
    rating: str
    reason: str | None
    comment: str | None


def insert_answer(
    conn: psycopg.Connection,
    public_id: str,
    question: str,
    answer: str,
    abstained: bool,
    citations_json: str,
    chat_model: str,
    embedding_model: str,
    threshold: float,
    conversation_id: int | None,
    scope_json: str | None,
) -> None:
    conn.execute(
        "INSERT INTO answers (public_id, question, answer, abstained, citations,"
        " chat_model, embedding_model, abstain_threshold, conversation_id, scope)"
        " VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
        (
            public_id,
            question,
            answer,
            abstained,
            citations_json,
            chat_model,
            embedding_model,
            threshold,
            conversation_id,
            scope_json,
        ),
    )


def upsert_feedback(
    conn: psycopg.Connection,
    answer_public_id: str,
    rating: str,
    reason: str | None,
    comment: str | None,
) -> int:
    """Store or replace the one feedback row for an answer; return the rows
    written (0 when no answer has that public id)."""
    cur = conn.execute(
        "INSERT INTO feedback (answer_id, rating, reason, comment)"
        " SELECT id, %s, %s, %s FROM answers WHERE public_id = %s"
        " ON CONFLICT (answer_id) DO UPDATE SET rating = EXCLUDED.rating,"
        " reason = EXCLUDED.reason, comment = EXCLUDED.comment,"
        " updated_at = now()",
        (rating, reason, comment, answer_public_id),
    )
    return cur.rowcount


def list_feedback_rows(conn: psycopg.Connection) -> list[FeedbackRow]:
    rows = conn.execute(
        "SELECT a.public_id, a.question, a.answer, a.abstained, a.citations,"
        " a.chat_model, a.embedding_model, a.abstain_threshold,"
        " f.rating, f.reason, f.comment"
        " FROM feedback f JOIN answers a ON a.id = f.answer_id ORDER BY f.id"
    ).fetchall()
    return [FeedbackRow(*r) for r in rows]
