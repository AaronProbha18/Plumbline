"""Plain SQL for conversations: one function per query, rows with internal ids."""

import json
from dataclasses import dataclass
from datetime import datetime

import psycopg


@dataclass(frozen=True)
class ConversationSummary:
    public_id: str
    title: str
    updated_at: datetime


@dataclass(frozen=True)
class ConversationRow:
    id: int
    public_id: str
    title: str
    scope: list[dict] | None


@dataclass(frozen=True)
class TurnRow:
    public_id: str
    question: str
    answer: str
    abstained: bool
    citations: list[dict]
    scope: list[dict] | None


def insert(conn: psycopg.Connection, public_id: str, title: str) -> int:
    """Insert a conversation with the title as given; return its internal id."""
    (conv_id,) = conn.execute(
        "INSERT INTO conversations (public_id, title) VALUES (%s, %s) RETURNING id",
        (public_id, title),
    ).fetchone()
    return conv_id


def resolve(conn: psycopg.Connection, public_id: str) -> int | None:
    row = conn.execute(
        "SELECT id FROM conversations WHERE public_id = %s", (public_id,)
    ).fetchone()
    return row[0] if row else None


def touch(
    conn: psycopg.Connection, conv_id: int, scope: list[dict] | None = None
) -> None:
    """Bump updated_at and copy the latest turn's scope (None = All documents)."""
    conn.execute(
        "UPDATE conversations SET updated_at = now(), scope = %s WHERE id = %s",
        (None if scope is None else json.dumps(scope), conv_id),
    )


def list_all(conn: psycopg.Connection) -> list[ConversationSummary]:
    rows = conn.execute(
        "SELECT public_id, title, updated_at FROM conversations"
        " ORDER BY updated_at DESC, id DESC"
    ).fetchall()
    return [ConversationSummary(*r) for r in rows]


def get(conn: psycopg.Connection, public_id: str) -> ConversationRow | None:
    row = conn.execute(
        "SELECT id, public_id, title, scope FROM conversations WHERE public_id = %s",
        (public_id,),
    ).fetchone()
    return ConversationRow(*row) if row else None


def list_turns(conn: psycopg.Connection, conv_id: int) -> list[TurnRow]:
    rows = conn.execute(
        "SELECT public_id, question, answer, abstained, citations, scope FROM answers"
        " WHERE conversation_id = %s ORDER BY created_at, id",
        (conv_id,),
    ).fetchall()
    return [TurnRow(*r) for r in rows]


def indexed_document_ids(conn: psycopg.Connection, public_ids: list[str]) -> set[str]:
    """The given document public ids that still exist."""
    return {
        d
        for (d,) in conn.execute(
            "SELECT public_id FROM documents WHERE public_id = ANY(%s)", (public_ids,)
        )
    }


def update_title(
    conn: psycopg.Connection, public_id: str, title: str
) -> ConversationSummary | None:
    """None when unknown."""
    row = conn.execute(
        "UPDATE conversations SET title = %s, updated_at = now() WHERE public_id = %s"
        " RETURNING public_id, title, updated_at",
        (title, public_id),
    ).fetchone()
    return ConversationSummary(*row) if row else None


def delete(conn: psycopg.Connection, public_id: str) -> bool:
    cur = conn.execute("DELETE FROM conversations WHERE public_id = %s", (public_id,))
    return cur.rowcount == 1
