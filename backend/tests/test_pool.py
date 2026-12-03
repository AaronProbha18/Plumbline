import socket
import time
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient
from psycopg_pool import PoolTimeout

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


def test_unavailable_postgres_is_a_500_after_the_borrow_timeout(monkeypatch):
    app = _app(monkeypatch, _closed_port_url())

    with TestClient(app, raise_server_exceptions=False) as client:
        start = time.monotonic()
        r = client.get("/_pid")
        elapsed = time.monotonic() - start

    assert r.status_code == 500
    assert 4.5 <= elapsed < 8  # the 5 s borrow timeout ended the request


def test_unavailable_postgres_raises_pool_timeout(monkeypatch):
    app = _app(monkeypatch, _closed_port_url())

    with TestClient(app) as client, pytest.raises(PoolTimeout):
        client.get("/_pid")
