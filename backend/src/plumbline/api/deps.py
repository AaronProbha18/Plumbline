"""Request-scoped dependency providers shared by every router."""

from collections.abc import Iterator
from functools import cache
from typing import Annotated

import psycopg
from fastapi import Depends

from plumbline import conversations, models
from plumbline.connectors import FileConnector
from plumbline.connectors.registry import load_connectors
from plumbline.core.settings import Settings
from plumbline.features.collections import service as collections_service
from plumbline.feedback import record_answer
from plumbline.retrieval import retrieve


def get_settings() -> Settings:
    # ponytail: rebuilt per request so env-patching tests work; cache when #23 adds saved settings
    return Settings.from_env()


Cfg = Annotated[Settings, Depends(get_settings)]


def get_conn(settings: Cfg) -> Iterator[psycopg.Connection]:
    with psycopg.connect(
        settings.database_url, autocommit=True, connect_timeout=5
    ) as conn:
        yield conn


@cache
def get_connectors() -> dict[str, FileConnector]:
    return load_connectors()


@cache
def _embeddings(settings: Settings):
    return models.embeddings(settings)


class _LazyEmbeddings:
    """Builds the model on first embed, so 415/422 work without a model configured."""

    def __init__(self, settings: Settings):
        self.settings = settings

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return _embeddings(self.settings).embed_documents(texts)

    def embed_query(self, text: str) -> list[float]:
        return _embeddings(self.settings).embed_query(text)


def get_embeddings(settings: Cfg) -> _LazyEmbeddings:
    return _LazyEmbeddings(settings)


@cache
def _chat_model(settings: Settings):
    return models.chat_model(settings)


class _LazyLLM:
    """Builds the model on first use, so abstentions work without a model configured."""

    def __init__(self, settings: Settings):
        self.settings = settings

    def invoke(self, prompt):
        return _chat_model(self.settings).invoke(prompt)


def get_llm(settings: Cfg) -> _LazyLLM:
    return _LazyLLM(settings)


Conn = Annotated[psycopg.Connection, Depends(get_conn)]


def get_retriever(conn: Conn, embeddings: Annotated[object, Depends(get_embeddings)]):
    return lambda question, top_k, collection_ids=None: retrieve(
        conn, embeddings, question, top_k, collection_ids
    )


def get_scoper(conn: Conn):
    return lambda public_ids: collections_service.resolve_scope(conn, public_ids)


# ponytail: chat logic, not a provider; moves to features/chat/service.py in #98
class Recorder:
    """Records an answer in a conversation; model ids come from Settings."""

    def __init__(self, conn: psycopg.Connection, settings: Settings):
        self.conn = conn
        self.settings = settings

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
                chat_model=self.settings.llm or "",
                embedding_model=self.settings.embeddings or "",
                threshold=threshold,
                conversation_id=conv_id,
                scope=scope,
            )
            conversations.touch(self.conn, conv_id, scope)
        return answer_id, conversation_id


def get_recorder(conn: Conn, settings: Cfg) -> Recorder:
    return Recorder(conn, settings)
