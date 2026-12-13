import logging
import time

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg_pool import ConnectionPool, PoolTimeout
from test_pool import _closed_port_url

from plumbline.api import app as app_module
from plumbline.api.app import create_app
from plumbline.api.deps import get_job_runner
from plumbline.features.documents import service as documents_service
from plumbline.features.starter_questions import service as sq_service
from plumbline.infra import jobs
from plumbline.infra.jobs import InProcessJobRunner
from plumbline.ingest.pipeline import indexed_models, is_mismatch

SHORT_WAIT = 0.2


def _app(monkeypatch, url, embeddings=None):
    # Patched in both modules that read it (app.py imports it by name) so a down
    # Postgres does not cost the production 1 s per startup check.
    monkeypatch.setattr(jobs, "STARTUP_DB_WAIT", SHORT_WAIT)
    monkeypatch.setattr(app_module, "STARTUP_DB_WAIT", SHORT_WAIT)
    monkeypatch.setenv("DATABASE_URL", url)
    if embeddings:
        monkeypatch.setenv("PLUMBLINE_EMBEDDINGS", embeddings)
    else:  # the startup fill runs only with a model configured; keep a dev shell's out
        monkeypatch.delenv("PLUMBLINE_EMBEDDINGS", raising=False)
    return create_app()


@pytest.mark.db
def test_startup_fails_jobs_the_last_run_left_active(
    migrate, database_url, monkeypatch
):
    migrate()
    with psycopg.connect(database_url, autocommit=True) as conn:
        conn.execute(
            "INSERT INTO jobs (public_id, kind, state, payload)"
            " VALUES ('job_old', 'recheck_all', 'running', '{}')"
        )
    app = _app(monkeypatch, database_url)

    with TestClient(app):
        assert isinstance(app.state.job_runner, InProcessJobRunner)
        job = app.state.job_runner.status("job_old")

    assert (job["state"], job["error"]) == ("failed", "interrupted by restart")


def test_get_job_runner_returns_the_app_runner(monkeypatch):
    app = _app(monkeypatch, _closed_port_url())

    with TestClient(app):
        request = type("R", (), {"app": app})()
        assert get_job_runner(request) is app.state.job_runner


def test_startup_survives_postgres_being_down(monkeypatch, caplog):
    app = _app(monkeypatch, _closed_port_url())

    with caplog.at_level(logging.ERROR, logger="plumbline.api.app"), TestClient(app):
        pass

    assert "could not recover interrupted jobs" in caplog.text


def _document(conn, public_id="doc_A", hash_="a"):
    conn.execute(
        "INSERT INTO documents (public_id, content_hash, title, filename, connector)"
        " VALUES (%s, repeat(%s, 64), 'Manual', 'm.pdf', 'pdf')",
        (public_id, hash_),
    )


def _sweeps(database_url):
    with psycopg.connect(database_url) as conn:
        return conn.execute(
            "SELECT state FROM jobs WHERE kind = 'starter_questions' ORDER BY id"
        ).fetchall()


@pytest.fixture
def app_logs():
    """Records of `plumbline.api.app`. Not caplog: `migrate` runs alembic's fileConfig,
    which replaces the root handlers caplog installed."""
    records: list[logging.LogRecord] = []
    handler = logging.Handler()
    handler.emit = records.append
    logger = logging.getLogger("plumbline.api.app")
    logger.addHandler(handler)
    yield records
    logger.removeHandler(handler)


@pytest.fixture
def queued_stays_queued(monkeypatch):
    """A submitted job is recorded but not run, so its row can be read as `queued`."""
    monkeypatch.setattr(InProcessJobRunner, "_run", lambda self, job_id: None)


@pytest.mark.db
def test_startup_queues_one_sweep_for_unprocessed_documents(
    migrate, database_url, monkeypatch, queued_stays_queued
):
    migrate()
    with psycopg.connect(database_url, autocommit=True) as conn:
        _document(conn)

    with TestClient(_app(monkeypatch, database_url)):
        pass

    assert _sweeps(database_url) == [("queued",)]


@pytest.mark.db
def test_startup_queues_nothing_when_every_document_is_processed(
    migrate, database_url, monkeypatch, queued_stays_queued
):
    migrate()
    with psycopg.connect(database_url, autocommit=True) as conn:
        _document(conn)
        conn.execute(
            "INSERT INTO starter_question_runs (document_id, processed_at, generated, kept)"
            " SELECT id, now(), 0, 0 FROM documents"
        )

    with TestClient(_app(monkeypatch, database_url)):
        pass

    assert _sweeps(database_url) == []


@pytest.mark.db
def test_startup_replaces_an_interrupted_sweep(
    migrate, database_url, monkeypatch, queued_stays_queued
):
    migrate()
    with psycopg.connect(database_url, autocommit=True) as conn:
        _document(conn)
        conn.execute(
            "INSERT INTO jobs (public_id, kind, state, payload)"
            " VALUES ('job_old', 'starter_questions', 'running', '{}')"
        )

    with TestClient(_app(monkeypatch, database_url)):
        pass

    assert _sweeps(database_url) == [("failed",), ("queued",)]


def test_startup_skips_the_check_after_a_failed_recovery(monkeypatch):
    def fail(self):
        raise RuntimeError("down")

    checked = []
    monkeypatch.setattr(InProcessJobRunner, "recover_interrupted", fail)
    monkeypatch.setattr(
        sq_service, "has_unprocessed", lambda conn: checked.append(conn)
    )

    with TestClient(_app(monkeypatch, _closed_port_url())):
        pass

    assert checked == []


@pytest.mark.db
def test_startup_survives_a_timed_out_check_connection(
    migrate, database_url, monkeypatch, app_logs
):
    migrate()
    real, waits = ConnectionPool.connection, []

    def connection(self, timeout=None):
        waits.append(timeout)
        if len(waits) == 2:  # the check's connection; the first is recovery's
            time.sleep(timeout)
            raise PoolTimeout("no connection")
        return real(self, timeout=timeout)

    monkeypatch.setattr(ConnectionPool, "connection", connection)
    app = _app(monkeypatch, database_url)

    start = time.monotonic()
    with TestClient(app):
        elapsed = time.monotonic() - start

    assert waits[:2] == [SHORT_WAIT, SHORT_WAIT]
    assert elapsed < 2 * SHORT_WAIT + 1
    assert any("starter questions sweep" in r.getMessage() for r in app_logs)


@pytest.mark.db
def test_startup_logs_a_failing_submit_and_still_starts(
    migrate, database_url, monkeypatch, app_logs
):
    migrate()
    with psycopg.connect(database_url, autocommit=True) as conn:
        _document(conn)

    def fail(self, kind, payload):
        raise RuntimeError("boom")

    monkeypatch.setattr(InProcessJobRunner, "submit", fail)
    app = _app(monkeypatch, database_url)

    with TestClient(app):
        assert isinstance(app.state.job_runner, InProcessJobRunner)

    (record,) = [r for r in app_logs if "starter questions sweep" in r.getMessage()]
    assert record.exc_info and record.exc_info[0] is RuntimeError


def _models(database_url):
    with psycopg.connect(database_url) as conn:
        return conn.execute(
            "SELECT public_id, embedding_model FROM documents ORDER BY public_id"
        ).fetchall()


def _unrecorded_doc(conn, public_id, hash_, model=None):
    conn.execute(
        "INSERT INTO documents (public_id, content_hash, title, filename, connector,"
        " embedding_model) VALUES (%s, repeat(%s, 64), 'T', 't.pdf', 'pdf', %s)",
        (public_id, hash_, model),
    )


def _fill_logs(records):
    return [r.getMessage() for r in records if "embedding model" in r.getMessage()]


@pytest.mark.db
def test_startup_records_the_model_on_unrecorded_documents_and_logs_the_count(
    migrate, database_url, monkeypatch, app_logs, queued_stays_queued
):
    migrate()
    with psycopg.connect(database_url, autocommit=True) as conn:
        _unrecorded_doc(conn, "doc_A", "a")
        _unrecorded_doc(conn, "doc_B", "b")
        _unrecorded_doc(conn, "doc_C", "c", model="ollama:old")

    with TestClient(_app(monkeypatch, database_url, "ollama:new")):
        pass

    assert _models(database_url) == [
        ("doc_A", "ollama:new"),
        ("doc_B", "ollama:new"),
        ("doc_C", "ollama:old"),  # a recorded model is never overwritten
    ]
    assert _fill_logs(app_logs) == [
        "recorded embedding model ollama:new on 2 documents that had none"
    ]


@pytest.mark.db
def test_a_second_start_changes_and_logs_nothing(
    migrate, database_url, monkeypatch, app_logs, queued_stays_queued
):
    migrate()
    with psycopg.connect(database_url, autocommit=True) as conn:
        _unrecorded_doc(conn, "doc_A", "a")
    with TestClient(_app(monkeypatch, database_url, "ollama:new")):
        pass
    app_logs.clear()

    with TestClient(_app(monkeypatch, database_url, "ollama:new")):
        pass

    assert _models(database_url) == [("doc_A", "ollama:new")]
    assert _fill_logs(app_logs) == []


@pytest.mark.db
def test_a_later_start_with_another_model_leaves_ids_and_is_a_mismatch(
    migrate, database_url, monkeypatch, queued_stays_queued
):
    migrate()
    with psycopg.connect(database_url, autocommit=True) as conn:
        _unrecorded_doc(conn, "doc_A", "a")
    with TestClient(_app(monkeypatch, database_url, "ollama:model-a")):
        pass

    with TestClient(_app(monkeypatch, database_url, "ollama:model-b")):
        pass

    assert _models(database_url) == [("doc_A", "ollama:model-a")]
    with psycopg.connect(database_url) as conn:
        assert is_mismatch(indexed_models(conn), "ollama:model-b")


@pytest.mark.db
def test_no_configured_model_skips_the_fill(
    migrate, database_url, monkeypatch, queued_stays_queued
):
    migrate()
    with psycopg.connect(database_url, autocommit=True) as conn:
        _unrecorded_doc(conn, "doc_A", "a")
    calls = []
    monkeypatch.setattr(
        documents_service, "fill_unrecorded_models", lambda *a: calls.append(a)
    )

    with TestClient(_app(monkeypatch, database_url)):
        pass

    assert calls == []
    assert _models(database_url) == [("doc_A", None)]


def test_no_fill_is_attempted_after_a_failed_recovery(monkeypatch):
    def fail(self):
        raise RuntimeError("down")

    calls = []
    monkeypatch.setattr(InProcessJobRunner, "recover_interrupted", fail)
    monkeypatch.setattr(
        documents_service, "fill_unrecorded_models", lambda *a: calls.append(a)
    )

    with TestClient(_app(monkeypatch, _closed_port_url(), "ollama:new")):
        pass

    assert calls == []


@pytest.mark.db
def test_a_timed_out_fill_leaves_the_rows_null_and_the_next_start_fills_them(
    migrate, database_url, monkeypatch, app_logs, queued_stays_queued
):
    migrate()
    with psycopg.connect(database_url, autocommit=True) as conn:
        _unrecorded_doc(conn, "doc_A", "a")
    real, waits = ConnectionPool.connection, []

    def connection(self, timeout=None):
        waits.append(timeout)
        if len(waits) == 2:  # the fill's connection; the first is recovery's
            time.sleep(timeout)
            raise PoolTimeout("no connection")
        return real(self, timeout=timeout)

    with monkeypatch.context() as patched:
        patched.setattr(ConnectionPool, "connection", connection)
        start = time.monotonic()
        with TestClient(_app(monkeypatch, database_url, "ollama:new")):
            elapsed = time.monotonic() - start

    assert waits[:2] == [SHORT_WAIT, SHORT_WAIT]
    assert elapsed < 2 * SHORT_WAIT + 1
    assert _models(database_url) == [("doc_A", None)]
    assert any(
        "could not record the embedding model" in r.getMessage() for r in app_logs
    )

    with TestClient(_app(monkeypatch, database_url, "ollama:new")):
        pass

    assert _models(database_url) == [("doc_A", "ollama:new")]
