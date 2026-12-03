"""record_turn against real Postgres: the transaction and the stored rows."""

import psycopg
import pytest

from plumbline.features.conversations import service

pytestmark = pytest.mark.db

RESULT = {"answer": "a", "citations": [], "abstained": False}


@pytest.fixture
def conn(migrate, database_url):
    migrate()
    with psycopg.connect(database_url, autocommit=True) as c:
        yield c


def _recorder(conn):
    return service.Recorder(conn, "m", "e")


def test_recorder_creates_then_joins(conn):
    record = _recorder(conn)

    first_answer, conv = record("First question", RESULT, 0.3)
    before = service.list_all(conn)[0]["updated_at"]
    second_answer, joined = record("Second", RESULT, 0.3, conv)

    assert joined == conv and first_answer != second_answer
    assert [t["question"] for t in service.get(conn, conv)["turns"]] == [
        "First question",
        "Second",
    ]
    assert service.get(conn, conv)["title"] == "First question"
    assert service.list_all(conn)[0]["updated_at"] > before
    assert record.resolve(conv) and not record.resolve("conv_missing")


def test_recorder_failure_leaves_no_conversation(conn):
    with pytest.raises(KeyError):
        _recorder(conn)("q", {"answer": "a", "abstained": False}, 0.3)  # no citations

    assert service.list_all(conn) == []


def test_scope_is_copied_on_answers_and_conversations_and_survives_collection_changes(
    conn,
):
    conn.execute("INSERT INTO collections (public_id, name) VALUES ('col_hr', 'HR')")
    scope = [{"id": "col_hr", "name": "HR"}]
    recorder = _recorder(conn)
    result = {"answer": "a", "citations": [], "abstained": True}

    _, conv = recorder("q", result, 0.3, None, scope)
    got = service.get(conn, conv)
    assert got["scope"] == scope and got["turns"][0]["scope"] == scope

    conn.execute("UPDATE collections SET name = 'People'")
    conn.execute("DELETE FROM collections")
    got = service.get(conn, conv)
    assert got["scope"] == scope and got["turns"][0]["scope"] == scope

    recorder("q2", result, 0.3, conv)  # next turn with All documents
    got = service.get(conn, conv)
    assert got["scope"] is None
    assert [t["scope"] for t in got["turns"]] == [scope, None]
