"""Recorded answers and their ratings, so a rating can point at exactly what was said."""

import json
from pathlib import Path

import psycopg

from plumbline.core.errors import NotFound
from plumbline.core.ids import new_public_id
from plumbline.features.feedback import repo
from plumbline.features.feedback.schemas import FeedbackRequest
from plumbline.features.unanswered import service as unanswered_service


def record_answer(
    conn: psycopg.Connection,
    question: str,
    result: dict,
    *,
    chat_model: str,
    embedding_model: str,
    threshold: float,
    conversation_id: int | None = None,
    scope: list[dict] | None = None,
) -> str:
    """Insert one answer (or abstention) and return its public `ans_` id.

    Opens no transaction: the caller owns it, so the insert and `ensure_row` commit
    or roll back with whatever the caller is doing.
    """
    answer_id = new_public_id("ans")
    # Copied, not joined: a cited document may be deleted later (#12).
    citations = [
        {k: c[k] for k in ("id", "document_id", "title", "filename", "locator", "text")}
        for c in result["citations"]
    ]
    repo.insert_answer(
        conn,
        answer_id,
        question,
        result["answer"],
        result["abstained"],
        json.dumps(citations),
        chat_model,
        embedding_model,
        threshold,
        conversation_id,
        None if scope is None else json.dumps(scope),
    )
    # `not_searched`: it abstained only because documents on another embedding model
    # were left out (chat service), so it is not an unanswered question.
    if result["abstained"] and not result.get("not_searched"):
        unanswered_service.ensure_row(conn, answer_id)
    return answer_id


def save_feedback(conn: psycopg.Connection, req: FeedbackRequest) -> None:
    """Store or replace the one feedback row for an answer. Raises NotFound if no such answer."""
    with conn.transaction():
        written = repo.upsert_feedback(
            conn, req.answer_id, req.rating, req.reason, req.comment
        )
        if written == 1 and req.rating == "down":
            unanswered_service.ensure_row(conn, req.answer_id)
    if written != 1:
        raise NotFound("Answer not found")


def export_candidates(conn: psycopg.Connection) -> list[dict]:
    """One golden-shaped candidate per feedback row; a human fills in the rest."""
    out = []
    for row in repo.list_feedback_rows(conn):
        supporting = [
            {"document": Path(c["filename"]).stem, "locator": c["locator"]}
            for c in row.citations
        ]
        if row.rating == "up":
            answerable = not row.abstained
        elif row.reason == "should_have_answered":
            answerable, supporting = True, []
        else:
            answerable = None  # reviewer decides
        out.append(
            {
                "id": f"fb-{row.public_id}",
                "question": row.question,
                "answerable": answerable,
                "reference_answer": "",
                "key_fact": "",
                "supporting": supporting,
                "feedback": {
                    "rating": row.rating,
                    "reason": row.reason,
                    "comment": row.comment,
                    "answer": row.answer,
                    "chat_model": row.chat_model,
                    "embedding_model": row.embedding_model,
                    "abstain_threshold": row.abstain_threshold,
                },
            }
        )
    return out
