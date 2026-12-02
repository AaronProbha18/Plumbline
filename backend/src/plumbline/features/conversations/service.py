"""Conversations: titles, and the public shape of saved chats."""

import psycopg

from plumbline.core.errors import InvalidInput, NotFound
from plumbline.features.conversations import repo

TITLE_CUT = 80
TITLE_MAX = 200


class InvalidTitle(InvalidInput, ValueError):
    """A title that is empty or longer than 200 characters after trimming."""


def _title_from_question(question: str) -> str:
    title = " ".join(question.split())
    if len(title) > TITLE_CUT:
        title = title[:TITLE_CUT] + "…"
    return title


def _clean(title: str) -> str:
    title = title.strip()
    if not 1 <= len(title) <= TITLE_MAX:
        raise InvalidTitle(f"title must be 1-{TITLE_MAX} characters")
    return title


def _summary(row: repo.ConversationSummary) -> dict:
    return {
        "conversation_id": row.public_id,
        "title": row.title,
        "updated_at": row.updated_at.isoformat(),
    }


def list_all(conn: psycopg.Connection) -> list[dict]:
    return [_summary(r) for r in repo.list_all(conn)]


def get(conn: psycopg.Connection, public_id: str) -> dict:
    """Raises NotFound. The three reads are separate autocommit statements."""
    conv = repo.get(conn, public_id)
    if conv is None:
        raise NotFound("Conversation not found")
    turns = repo.list_turns(conn, conv.id)
    cited = {c["document_id"] for t in turns for c in t.citations}
    indexed = repo.indexed_document_ids(conn, list(cited))
    return {
        "conversation_id": conv.public_id,
        "title": conv.title,
        "scope": conv.scope,
        "turns": [
            {
                "answer_id": t.public_id,
                "question": t.question,
                "answer": t.answer,
                "abstained": t.abstained,
                "scope": t.scope,
                "citations": [
                    {
                        "document_id": c["document_id"],
                        "title": c["title"],
                        "locator": c["locator"],
                        "indexed": c["document_id"] in indexed,
                    }
                    for c in t.citations
                ],
            }
            for t in turns
        ],
    }


def rename(conn: psycopg.Connection, public_id: str, title: str) -> dict:
    """Raises InvalidTitle or NotFound."""
    row = repo.update_title(conn, public_id, _clean(title))
    if row is None:
        raise NotFound("Conversation not found")
    return _summary(row)


def delete(conn: psycopg.Connection, public_id: str) -> None:
    """Delete the conversation; its answers and their feedback stay. Raises NotFound."""
    if not repo.delete(conn, public_id):
        raise NotFound("Conversation not found")
