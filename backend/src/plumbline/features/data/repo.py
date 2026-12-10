"""Plain SQL for the delete-everything action: one bulk delete per table, each returns its row count."""

import psycopg


def _delete(conn: psycopg.Connection, query: str) -> int:
    return conn.execute(query).rowcount


def delete_feedback(conn: psycopg.Connection) -> int:
    return _delete(conn, "DELETE FROM feedback")


def delete_answers(conn: psycopg.Connection) -> int:
    return _delete(conn, "DELETE FROM answers")


def delete_conversations(conn: psycopg.Connection) -> int:
    return _delete(conn, "DELETE FROM conversations")


def delete_unanswered_questions(conn: psycopg.Connection) -> int:
    return _delete(conn, "DELETE FROM unanswered_questions")


def delete_finished_jobs(conn: psycopg.Connection) -> int:
    """Queued and running rows are never touched."""
    return _delete(conn, "DELETE FROM jobs WHERE state IN ('succeeded', 'failed')")


def delete_documents(conn: psycopg.Connection) -> int:
    """Chunks, collection membership and starter questions go via ON DELETE CASCADE."""
    return _delete(conn, "DELETE FROM documents")
