import socket
import time
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient
from psycopg_pool import PoolTimeout

from plumbline.api import deps
from plumbline.api.app import create_app
from plumbline.api.deps import Conn


def _app(monkeypatch, url, size=1):
    monkeypatch.setenv("DATABASE_URL", url)
    monkeypatch.setenv("PLUMBLINE_DB_POOL_MIN", str(size))
    monkeypatch.setenv("PLUMBLINE_DB_POOL_MAX", str(size))
    app = create_app()

    # Test-only routes on this instance; the production app gets none.
    @app.get("/_pid")
    def pid(conn: Conn) -> int:
        return conn.execute("SELECT pg_backend_pid()").fetchone()[0]

    @app.get("/_sleep")
    def sleep(conn: Conn) -> str:
        conn.execute("SELECT pg_sleep(0.2)")
        return "ok"

    @app.get("/_tz")
    def tz(conn: Conn) -> str:
        return conn.execute("SHOW TimeZone").fetchone()[0]

    return app


def test_sequential_requests_reuse_one_connection(database_url, monkeypatch):
    with TestClient(_app(monkeypatch, database_url)) as client:
        pids = {client.get("/_pid").json() for _ in range(5)}

    assert len(pids) == 1


def test_overlapping_requests_wait_for_the_only_connection(database_url, monkeypatch):
    with TestClient(_app(monkeypatch, database_url)) as client:
        start = time.monotonic()
        with ThreadPoolExecutor(2) as ex:
            codes = list(ex.map(lambda _: client.get("/_sleep").status_code, range(2)))
        elapsed = time.monotonic() - start

    assert codes == [200, 200]
    assert elapsed >= 0.4  # two 0.2 s sleeps, serialised by max_size=1


def test_pool_is_closed_on_shutdown(database_url, monkeypatch):
    app = _app(monkeypatch, database_url)
    with TestClient(app):
        assert not app.state.pool.closed

    assert app.state.pool.closed


def _closed_port_url():
    with socket.socket() as s:  # a local port nothing listens on
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    return f"postgresql://u:p@127.0.0.1:{port}/d"


def test_unavailable_postgres_times_out_after_the_borrow_timeout(monkeypatch):
    monkeypatch.setattr(deps, "BORROW_TIMEOUT", 0.5)
    app = _app(monkeypatch, _closed_port_url())

    with TestClient(app) as client:
        # Timed from the request: startup (job recovery gives up after 1 s) and the
        # pool's shutdown (it joins a connect attempt of up to 5 s) are not the borrow.
        start = time.monotonic()
        with pytest.raises(PoolTimeout):
            client.get("/_pid")
        elapsed = time.monotonic() - start

    assert 0.4 <= elapsed < 3  # the 0.5 s borrow timeout ended the request


def test_pooled_connections_use_utc(database_url, monkeypatch):
    # PGOPTIONS makes the server default differ; the pool's own option must win.
    monkeypatch.setenv("PGOPTIONS", "-c TimeZone=Asia/Kolkata")
    app = _app(monkeypatch, database_url)

    with TestClient(app) as client:
        assert client.get("/_tz").json() == "UTC"
