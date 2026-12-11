"""Documents: upload, sample indexing, listing and deletion."""

import logging
from collections.abc import Callable
from dataclasses import asdict
from pathlib import Path
from typing import Any

import psycopg

import plumbline.features.collections.service as collections_service
from plumbline.core.errors import (
    EmbeddingDimensionMismatch,
    EmbeddingProviderUnavailable,
    JobFailed,
    NotFound,
    safe_parse_message,
)
from plumbline.core.protocols import JobRunner
from plumbline.core.retrieval import Scope
from plumbline.features.documents import repo
from plumbline.features.starter_questions.service import UNREACHABLE
from plumbline.ingest import ParseError
from plumbline.ingest.pipeline import (
    UnsupportedFileType,
    active_re_embed_job,
    indexed_models,
    ingest,
    is_mismatch,
)

log = logging.getLogger(__name__)

_PROBE = "dimension probe"
_BATCH = 64  # chunk texts per embedding call
_MAX_UNREACHABLE = 3  # in a row
_UNREACHABLE = "embedding model unreachable"


def _queue_starter_questions(runner: JobRunner) -> None:
    """Queue the question-writing sweep. The documents are already stored, so a failure
    here is logged, not raised; the next sweep picks them up."""
    try:
        runner.submit("starter_questions", {})
    except Exception:
        log.exception("starter questions job could not be submitted")


def upload(
    conn: psycopg.Connection,
    data: bytes,
    filename: str,
    connectors: dict[str, Any],
    embeddings: object,
    embedding_model: str | None,
    runner: JobRunner,
    collection_id: str | None = None,
) -> dict:
    """Ingest the file and add it to the collection, if one is given. The collection
    is checked first, so nothing is stored for an unknown one. Raises NotFound, or
    EmbeddingModelMismatch (see `ingest`).

    A new document (`created`) queues a `starter_questions` job right after ingest,
    without waiting for it. Returns the `IngestResult` as a dict. The pipeline commits
    on its own, so a failure while adding to the collection leaves the document stored.
    """
    if collection_id and not collections_service.exists(conn, collection_id):
        raise NotFound("Collection not found")
    result = ingest(conn, data, filename, connectors, embeddings, embedding_model)
    if result.created:
        _queue_starter_questions(runner)
    if collection_id:
        collections_service.add_document(conn, collection_id, result.document_id)
    return asdict(result)


def index_samples(
    conn: psycopg.Connection,
    directory: Path,
    connectors: dict[str, Any],
    embeddings: object,
    embedding_model: str | None,
    runner: JobRunner,
) -> dict:
    """Ingest every file in `directory`, sorted by name. `{"indexed", "failed"}`: a
    file with an unsupported type or that cannot be parsed goes into `failed` with its
    reason. Queues one `starter_questions` job if any file created a document. Raises
    NotFound if the directory is missing, EmbeddingModelMismatch (see `ingest`) at the
    first file that would be indexed under another model."""
    if not directory.is_dir():
        log.warning("samples directory not found: %s", directory)
        raise NotFound("samples directory not found")
    indexed, failed = [], []
    for path in sorted(p for p in directory.iterdir() if p.is_file()):
        try:
            result = ingest(
                conn,
                path.read_bytes(),
                path.name,
                connectors,
                embeddings,
                embedding_model,
            )
        except (UnsupportedFileType, ParseError) as exc:
            log.warning("sample %s failed: %s", path.name, exc, exc_info=exc)
            failed.append({"filename": path.name, "reason": safe_parse_message(exc)})
        else:
            indexed.append({"filename": path.name, **asdict(result)})
    if any(i["created"] for i in indexed):
        _queue_starter_questions(runner)
    return {"indexed": indexed, "failed": failed}


def fill_unrecorded_models(conn: psycopg.Connection, model: str) -> int:
    """Set the configured model on documents with none (made before it was recorded).
    One idempotent UPDATE, so concurrent starts are safe. Returns how many were set."""
    return repo.fill_unrecorded_model(conn, model)


def embedding_status(conn: psycopg.Connection, configured: str | None) -> dict:
    """The recorded models against the configured one, from the database only.
    Same rule as `ingest`; with no model configured there is nothing to compare.
    `pending_documents` counts the documents retrieval leaves out (not on the
    configured model); `re_embed_job_id` is the active re-embed job, if any."""
    indexed = indexed_models(conn)
    mismatch = bool(configured) and is_mismatch(indexed, configured)
    return {
        "status": "mismatch" if mismatch else "ok",
        "configured": configured,
        "indexed": indexed,
        "unrecorded": repo.count_unrecorded(conn),
        "pending_documents": repo.count_not_on_model(conn, configured)
        if configured
        else 0,
        "re_embed_job_id": (job[0] if (job := active_re_embed_job(conn)) else None),
    }


def start_re_embed(
    conn: psycopg.Connection,
    runner: JobRunner,
    embeddings: object,
    model: str | None,
) -> tuple[str, bool]:
    """Submit a `re_embed` job after checking the configured model's vectors fit the
    `chunks.embedding` column. Returns `(job_id, created)`; `created` is False when one
    is already running. Raises EmbeddingDimensionMismatch (409) on a different dimension and
    EmbeddingProviderUnavailable (503) when no model is configured or the probe can't
    connect (any other probe error stays a 500), before any job row is created
    or vector written."""
    if not model:
        raise EmbeddingProviderUnavailable(
            "No embedding model is configured. Set PLUMBLINE_EMBEDDINGS."
        )
    try:
        got = len(embeddings.embed_query(_PROBE))
    except UNREACHABLE as exc:  # anything else is a bug or a bad answer: a 500
        log.exception("embedding probe failed")
        raise EmbeddingProviderUnavailable(
            "The embedding model could not be reached. Check PLUMBLINE_EMBEDDINGS"
            " and that its service is running."
        ) from exc
    stored = repo.column_dimension(conn)
    if got != stored:
        raise EmbeddingDimensionMismatch(
            f"The configured embedding model makes {got}-dimension vectors, but the"
            f" index stores {stored}. Changing the dimension needs a migration."
        )
    return runner.submit("re_embed", {})


def _re_embed_document(
    conn: psycopg.Connection, pk: int, embeddings: object, model: str
) -> bool:
    """Embed the document's stored chunk text, then write the vectors and the model in
    one transaction. False if the document was deleted meanwhile: nothing is written."""
    chunks = repo.chunk_texts(conn, pk)
    vectors: list[list[float]] = []
    for i in range(0, len(chunks), _BATCH):
        vectors += embeddings.embed_documents([t for _, t in chunks[i : i + _BATCH]])
    with conn.transaction():
        if not repo.set_embedding_model(conn, pk, model):
            return False
        repo.set_vectors(conn, [c for c, _ in chunks], vectors)
    return True


def re_embed(
    conn: psycopg.Connection,
    payload: dict,
    *,
    embeddings: object,
    model: str,
    progress: Callable[[int, int], None],
) -> dict:
    """The job: re-embed the documents not recorded under `model`, lowest id first,
    one transaction each. The list is read again before each document, so one uploaded
    or deleted meanwhile needs no reconciling. A document whose re-embed fails stays
    as it was, is counted in `failed` and skipped for the rest of the run; a re-run
    picks it up. After `_MAX_UNREACHABLE` provider errors in a row (a success resets the
    count) the job ends `failed` with a fixed reason (JobFailed): nothing else would
    succeed either. Returns `{"re_embedded", "failed": [public ids]}`.
    `progress(done, total)` reports documents attempted of those seen so far."""
    done = re_embedded = unreachable = 0
    failed: list[str] = []
    attempted: list[int] = []
    while True:
        pending = repo.next_pending(conn, model, attempted)
        progress(done, done + (pending.remaining if pending else 0))
        if pending is None:
            return {"re_embedded": re_embedded, "failed": failed}
        attempted.append(pending.pk)
        try:
            re_embedded += _re_embed_document(conn, pending.pk, embeddings, model)
            unreachable = 0
        except Exception as exc:
            log.exception("re-embedding failed for document %s", pending.pk)
            failed.append(pending.public_id)
            unreachable = unreachable + 1 if isinstance(exc, UNREACHABLE) else 0
            if unreachable >= _MAX_UNREACHABLE:
                raise JobFailed(_UNREACHABLE) from None
        done += 1


def count_not_searched(
    conn: psycopg.Connection, model: str | None, scope: Scope
) -> int:
    """Documents in `scope` that retrieval leaves out because they are on another model.
    Documents with no model recorded are searched, so they are not counted. 0 when no
    model is configured: retrieval filters nothing then."""
    if not model:
        return 0
    return repo.count_on_other_model(conn, model, scope.collection_ids)


def list_documents(conn: psycopg.Connection) -> list[dict]:
    """Documents newest first, each with the collections it is in (`[]` for none)."""
    rows = repo.list_documents(conn)
    member_of = collections_service.of_documents(conn)
    return [
        {
            "document_id": r.public_id,
            "title": r.title,
            "connector": r.connector,
            "created_at": r.created_at,
            "collections": member_of.get(r.public_id, []),
        }
        for r in rows
    ]


def delete(conn: psycopg.Connection, public_id: str) -> None:
    """Delete the document and its chunks, and clear its passages from saved answers,
    in one transaction. Raises NotFound."""
    with conn.transaction():
        repo.clear_saved_passages(conn, public_id)
        if not repo.delete_document(conn, public_id):
            raise NotFound("Document not found")
