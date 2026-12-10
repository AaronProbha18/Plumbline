"""Saved conversations: title rules, public-id views, and recording a chat turn."""

import psycopg

from plumbline.core.errors import InvalidInput, NotFound
from plumbline.core.ids import new_public_id
from plumbline.features.conversations import repo
from plumbline.features.feedback.service import record_answer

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
        "updated_at": row.updated_at,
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
                        "id": c.get("id"),
                        "document_id": c["document_id"],
                        "title": c["title"],
                        "locator": c["locator"],
                        "text": c.get("text"),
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


def record_turn(
    conn: psycopg.Connection,
    question: str,
    result: dict,
    *,
    threshold: float,
    chat_model: str,
    embedding_model: str,
    conversation_id: str | None = None,
    scope: list[dict] | None = None,
) -> tuple[str, str]:
    """Record one answer in a conversation, a new one if none is given.

    Returns (answer_id, conversation_id). One transaction: if recording fails,
    no conversation is created and `touch` does not run. Raises NotFound for an
    unknown `conversation_id`, before anything is recorded.
    """
    with conn.transaction():
        if conversation_id is None:
            conversation_id = new_public_id("conv")
            conv_id = repo.insert(conn, conversation_id, _title_from_question(question))
        else:
            conv_id = repo.resolve(conn, conversation_id)
            if conv_id is None:
                raise NotFound("Conversation not found")
        answer_id = record_answer(
            conn,
            question,
            result,
            chat_model=chat_model,
            embedding_model=embedding_model,
            threshold=threshold,
            conversation_id=conv_id,
            scope=scope,
        )
        repo.touch(conn, conv_id, scope)
    return answer_id, conversation_id


class Recorder:
    """record_turn with the connection and model ids bound; what the chat route calls."""

    def __init__(self, conn: psycopg.Connection, chat_model: str, embedding_model: str):
        self.conn = conn
        self.chat_model = chat_model
        self.embedding_model = embedding_model

    def resolve(self, conversation_id: str) -> bool:
        return repo.resolve(self.conn, conversation_id) is not None

    def __call__(
        self,
        question: str,
        result: dict,
        threshold: float,
        conversation_id: str | None = None,
        scope: list[dict] | None = None,
    ) -> tuple[str, str]:
        return record_turn(
            self.conn,
            question,
            result,
            threshold=threshold,
            chat_model=self.chat_model,
            embedding_model=self.embedding_model,
            conversation_id=conversation_id,
            scope=scope,
        )
