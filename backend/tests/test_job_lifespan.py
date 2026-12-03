import logging

import psycopg
import pytest
from fastapi.testclient import TestClient
from test_pool import _closed_port_url

from plumbline.api.app import create_app
from plumbline.api.deps import get_job_runner
from plumbline.infra.jobs import InProcessJobRunner


def _app(monkeypatch, url):
    monkeypatch.setenv("DATABASE_URL", url)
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
