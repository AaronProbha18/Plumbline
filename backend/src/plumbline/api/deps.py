"""Request-scoped dependency providers shared by every router."""

from collections.abc import Iterator
from functools import cache
from typing import Annotated

import psycopg
from fastapi import Depends, Request

from plumbline.connectors import FileConnector
from plumbline.connectors.registry import load_connectors
from plumbline.core.protocols import JobRunner, Retriever
from plumbline.core.settings import Settings
from plumbline.features.collections import service as collections_service
from plumbline.features.conversations import service as conversations_service
from plumbline.features.documents import service as documents_service
from plumbline.infra import model_status, models
from plumbline.infra.pgvector import PgVectorRetriever


def get_settings() -> Settings:
    # ponytail: rebuilt per request so env-patching tests work; cache when #23 adds saved settings
    return Settings.from_env()


Cfg = Annotated[Settings, Depends(get_settings)]


BORROW_TIMEOUT = 5  # seconds; tests shorten it via monkeypatch


def get_conn(request: Request) -> Iterator[psycopg.Connection]:
    # Waits at most BORROW_TIMEOUT for a free connection, then raises PoolTimeout (a 500, as before).
    with request.app.state.pool.connection(timeout=BORROW_TIMEOUT) as conn:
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


def make_retriever(
    conn: psycopg.Connection, embeddings: object, *, model: str | None
) -> Retriever:
    return PgVectorRetriever(conn, embeddings, model=model)


def get_retriever(
    conn: Conn, embeddings: Annotated[object, Depends(get_embeddings)], settings: Cfg
):
    return make_retriever(conn, embeddings, model=settings.embeddings)


def get_left_out(conn: Conn, settings: Cfg):
    """How many documents in a search scope the model filter leaves out."""
    return lambda scope: documents_service.count_not_searched(
        conn, settings.embeddings, scope
    )


def get_chat_status(settings: Cfg, refresh: bool = False) -> dict[str, str | None]:
    # Called through the module at request time, never `from ... import chat_status`:
    # tests patch and spy on `model_status.chat_status`, and a bound name would miss them.
    return model_status.chat_status(settings, refresh)


ChatStatus = Annotated[dict[str, str | None], Depends(get_chat_status)]


def get_embedding_status(conn: Conn, settings: Cfg) -> dict:
    return documents_service.embedding_status(conn, settings.embeddings)


EmbeddingModelStatus = Annotated[dict, Depends(get_embedding_status)]


def get_job_runner(request: Request) -> JobRunner:
    return request.app.state.job_runner


Runner = Annotated[JobRunner, Depends(get_job_runner)]


def get_scoper(conn: Conn):
    return lambda public_ids: collections_service.resolve_scope(conn, public_ids)


def get_recorder(conn: Conn, settings: Cfg) -> conversations_service.Recorder:
    return conversations_service.Recorder(
        conn, settings.llm or "", settings.embeddings or ""
    )
