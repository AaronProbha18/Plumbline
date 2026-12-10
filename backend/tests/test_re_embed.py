"""Re-embedding: the dimension probe and the `re_embed` job, on a real database."""

import psycopg
import pytest
from fake_embeddings import FakeEmbeddings
from fake_jobs import FakeJobRunner

from plumbline.core.errors import Conflict
from plumbline.features.documents import repo, service

pytestmark = pytest.mark.db


@pytest.fixture
def conn(migrate, database_url):
    migrate()
    with psycopg.connect(database_url, autocommit=True) as c:
        yield c


def _seed_row(conn):
    (doc,) = conn.execute(
        "INSERT INTO documents (public_id, content_hash, title, filename, connector)"
        " VALUES ('doc_a', repeat('a', 64), 't', 'f.pdf', 'pdf') RETURNING id"
    ).fetchone()
    conn.execute(
        "INSERT INTO chunks (document_id, ordinal, text, locator, embedding)"
        " VALUES (%s, 0, 'x', 'p. 1', '[0,0,0,0,0,0,0,1]')",
        (doc,),
    )


def test_the_column_dimension_is_its_type_modifier(conn):
    assert repo.column_dimension(conn) == 8  # the test schema is vector(8)


@pytest.mark.parametrize("rows", [0, 1], ids=["empty table", "one row"])
def test_a_matching_dimension_submits_the_job(conn, rows):
    if rows:
        _seed_row(conn)
    runner = FakeJobRunner()

    assert service.start_re_embed(conn, runner, FakeEmbeddings(dim=8)) == (
        "job_x",
        True,
    )
    assert runner.submitted == [("re_embed", {})]


@pytest.mark.parametrize("rows", [0, 1], ids=["empty table", "one row"])
def test_a_different_dimension_is_refused_and_changes_nothing(conn, rows):
    if rows:
        _seed_row(conn)
    runner = FakeJobRunner()

    with pytest.raises(Conflict) as err:
        service.start_re_embed(conn, runner, FakeEmbeddings(dim=4))

    assert str(err.value) == (
        "The configured embedding model makes 4-dimension vectors, but the index"
        " stores 8. Changing the dimension needs a migration."
    )
    assert runner.submitted == []
    assert conn.execute("SELECT count(*) FROM jobs").fetchone() == (0,)
    stored = conn.execute("SELECT embedding::text FROM chunks").fetchall()
    assert stored == ([("[0,0,0,0,0,0,0,1]",)] if rows else [])
