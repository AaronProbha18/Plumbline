"""Request-scoped dependency providers shared by every router."""

import os
from collections.abc import Iterator
from functools import cache
from typing import Annotated

import psycopg
from fastapi import Depends

from plumbline import collections, conversations, models
from plumbline.connectors import FileConnector
from plumbline.connectors.registry import load_connectors
from plumbline.db import database_url
from plumbline.feedback import record_answer
from plumbline.graph import DEFAULT_THRESHOLD
from plumbline.retrieval import retrieve


def get_conn() -> Iterator[psycopg.Connection]:
    url = database_url()
    with psycopg.connect(url, autocommit=True, connect_timeout=5) as conn:
        yield conn


@cache
def get_connectors() -> dict[str, FileConnector]:
    return load_connectors()


@cache
def _embeddings():
    return models.embeddings()


class _LazyEmbeddings:
    """Builds the model on first embed, so 415/422 work without a model configured."""

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return _embeddings().embed_documents(texts)

    def embed_query(self, text: str) -> list[float]:
        return _embeddings().embed_query(text)


def get_embeddings() -> _LazyEmbeddings:
    return _LazyEmbeddings()


@cache
def _chat_model():
    return models.chat_model()


class _LazyLLM:
    """Builds the model on first use, so abstentions work without a model configured."""

    def invoke(self, prompt):
        return _chat_model().invoke(prompt)


def get_llm() -> _LazyLLM:
    return _LazyLLM()


Conn = Annotated[psycopg.Connection, Depends(get_conn)]


def get_retriever(conn: Conn, embeddings: Annotated[object, Depends(get_embeddings)]):
    return lambda question, top_k, collection_ids=None: retrieve(
        conn, embeddings, question, top_k, collection_ids
    )


def get_scoper(conn: Conn):
    return lambda public_ids: collections.resolve_scope(conn, public_ids)


# ponytail: chat logic, not a provider; moves to features/chat/service.py in #98
class Recorder:
    """Records an answer in a conversation; model ids come from the environment."""

    def __init__(self, conn: psycopg.Connection):
        self.conn = conn

    def resolve(self, conversation_id: str) -> bool:
        return conversations.resolve(self.conn, conversation_id) is not None

    def __call__(
        self,
        question,
        result,
        threshold,
        conversation_id: str | None = None,
        scope: list[dict] | None = None,
    ) -> tuple[str, str]:
        """Return (answer_id, conversation_id); a new conversation if none is given."""
        with self.conn.transaction():
            if conversation_id is None:
                conv_id, conversation_id = conversations.create(self.conn, question)
            else:
                conv_id = conversations.resolve(self.conn, conversation_id)
            answer_id = record_answer(
                self.conn,
                question,
                result,
                chat_model=os.environ.get("PLUMBLINE_LLM", ""),
                embedding_model=os.environ.get("PLUMBLINE_EMBEDDINGS", ""),
                threshold=threshold,
                conversation_id=conv_id,
                scope=scope,
            )
            conversations.touch(self.conn, conv_id, scope)
        return answer_id, conversation_id


def get_recorder(conn: Conn) -> Recorder:
    return Recorder(conn)


def abstain_threshold() -> float:
    return float(os.environ.get("PLUMBLINE_ABSTAIN_THRESHOLD", DEFAULT_THRESHOLD))
