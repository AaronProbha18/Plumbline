import psycopg
import pytest

from plumbline.features.collections import repo

pytestmark = pytest.mark.db


@pytest.fixture
def conn(migrate, database_url):
    migrate()
    with psycopg.connect(database_url, autocommit=True) as c:
        yield c


def test_duplicate_name_ignoring_case_is_duplicate_key(conn):
    repo.insert(conn, "col_a", "HR")

    with pytest.raises(repo.DuplicateKey):
        repo.insert(conn, "col_b", "hr")
    repo.insert(conn, "col_c", "Other")
    with pytest.raises(repo.DuplicateKey):
        repo.update_name(conn, "col_c", "HR")


def test_unrelated_unique_violation_is_not_translated(conn):
    repo.insert(conn, "col_a", "HR")

    with pytest.raises(psycopg.errors.UniqueViolation) as caught:
        repo.insert(conn, "col_a", "Other")

    assert caught.value.diag.constraint_name == "collections_public_id_key"
