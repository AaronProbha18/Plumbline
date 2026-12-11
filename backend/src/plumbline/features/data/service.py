"""Delete everything: the history, and the documents too when asked."""

import psycopg

from plumbline.core.errors import InvalidInput
from plumbline.features.data import repo

CONFIRM_PHRASE = "delete everything"


class WrongConfirmation(InvalidInput, ValueError):
    """`confirm` is not the exact phrase; nothing was deleted."""


def delete_everything(
    conn: psycopg.Connection, confirm: str, include_documents: bool
) -> dict:
    """Delete conversations, answers, feedback, unanswered questions and finished jobs
    in one transaction; also documents (with their chunks, collection membership and
    starter questions) when `include_documents`. Collections and queued or running jobs
    stay. Returns the count deleted per table. Raises WrongConfirmation."""
    if confirm != CONFIRM_PHRASE:
        raise WrongConfirmation(f"confirm must be exactly '{CONFIRM_PHRASE}'")
    with conn.transaction():
        feedback = repo.delete_feedback(conn)
        answers = repo.delete_answers(conn)
        conversations = repo.delete_conversations(conn)
        unanswered_questions = repo.delete_unanswered_questions(conn)
        jobs = repo.delete_finished_jobs(conn)
        documents = repo.delete_documents(conn) if include_documents else 0
    return {
        "conversations": conversations,
        "answers": answers,
        "feedback": feedback,
        "unanswered_questions": unanswered_questions,
        "jobs": jobs,
        "documents": documents,
    }
