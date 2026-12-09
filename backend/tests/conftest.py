import secrets
from pathlib import Path

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from psycopg import sql
from psycopg_pool import ConnectionPool

from plumbline.core.settings import Settings
from plumbline.infra.jobs import InProcessJobRunner


@pytest.fixture(scope="session")
def database_url():
    """A throwaway database with pgvector, created for this test run and dropped after."""
    admin_url = Settings.from_env().database_url
    try:
        admin = psycopg.connect(admin_url, autocommit=True, connect_timeout=3)
    except psycopg.OperationalError as exc:
        pytest.skip(
            f"Postgres unreachable at DATABASE_URL ({exc}); run `docker compose up -d db`"
        )

    name = f"plumbline_test_{secrets.token_hex(4)}"
    admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    url = psycopg.conninfo.make_conninfo(admin_url, dbname=name)
    try:
        with psycopg.connect(url, autocommit=True) as conn:
            conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
        yield url
    finally:
        admin.execute(
            sql.SQL("DROP DATABASE {} WITH (FORCE)").format(sql.Identifier(name))
        )
        admin.close()


_AT_HEAD: set[str] = set()  # databases (this process) already migrated to head


@pytest.fixture
def migrate(request, database_url, monkeypatch):
    """Alembic on the isolated database (8-dim vectors).

    `migrate()` (head) reuses a schema an earlier test left at head and empties its
    tables; any other revision starts from base. Modules marked `fresh_schema` always
    start from base and leave the database at base.
    """
    monkeypatch.setenv("DATABASE_URL", database_url)
    monkeypatch.setenv("PLUMBLINE_EMBEDDING_DIM", "8")
    cfg = Config(Path(__file__).parents[1] / "alembic.ini")
    reuse = request.node.get_closest_marker("fresh_schema") is None

    def run(rev="head"):
        if reuse and rev == "head":
            if database_url in _AT_HEAD:
                _truncate(database_url)
            else:
                command.upgrade(cfg, "head")
                _AT_HEAD.add(database_url)
            return
        if database_url in _AT_HEAD:
            command.downgrade(cfg, "base")
            _AT_HEAD.discard(database_url)
        command.upgrade(cfg, rev)

    yield run
    if not reuse or database_url not in _AT_HEAD:
        _AT_HEAD.discard(database_url)
        command.downgrade(cfg, "base")


def _truncate(url):
    with psycopg.connect(url, autocommit=True) as conn:
        tables = conn.execute(
            "SELECT quote_ident(tablename) FROM pg_tables"
            " WHERE schemaname = 'public' AND tablename <> 'alembic_version'"
        ).fetchall()
        if tables:
            conn.execute(
                "TRUNCATE "
                + ", ".join(t for (t,) in tables)
                + " RESTART IDENTITY CASCADE"
            )


@pytest.fixture
def job_handlers():
    """The handlers `job_runner` runs; a test sets its kind before submitting."""
    return {}


@pytest.fixture
def job_runner(migrate, database_url, job_handlers):
    """A real runner on the test database, for tests that run jobs end to end."""
    migrate()
    with ConnectionPool(
        database_url, min_size=1, max_size=5, kwargs={"autocommit": True}
    ) as pool:
        runner = InProcessJobRunner(pool, job_handlers)
        yield runner
        runner.shutdown()
