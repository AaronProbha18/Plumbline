import json

import psycopg
import pytest

from plumbline.features.conversations import repo

pytestmark = pytest.mark.db


@pytest.fixture
def conn(migrate, database_url):
    migrate()
    with psycopg.connect(database_url, autocommit=True) as c:
        yield c


def _answer(conn, conv_id, doc="doc_1"):
    citations = json.dumps([{"document_id": doc, "title": "Doc", "locator": "p. 1"}])
    conn.execute(
        "INSERT INTO answers (public_id, question, answer, abstained, citations,"
        " chat_model, embedding_model, abstain_threshold, conversation_id)"
        " VALUES ('ans_' || %s, 'q', 'a', false, %s::jsonb, 'm', 'e', 0.3, %s)",
        (str(conv_id), citations, conv_id),
    )


def test_insert_keeps_the_title_and_resolve_round_trips(conn):
    long_title = "x" * 200

    conv_id = repo.insert(conn, "conv_a", long_title)

    assert repo.resolve(conn, "conv_a") == conv_id
    assert repo.get(conn, "conv_a").title == long_title
    assert repo.resolve(conn, "conv_missing") is None


def test_list_all_newest_first_and_empty(conn):
    assert repo.list_all(conn) == []
    first = repo.insert(conn, "conv_a", "first")
    repo.insert(conn, "conv_b", "second")
    assert [c.title for c in repo.list_all(conn)] == ["second", "first"]

    repo.touch(conn, first)

    assert [c.public_id for c in repo.list_all(conn)] == ["conv_a", "conv_b"]


def test_get_scope_turns_and_indexed_documents(conn):
    conv_id = repo.insert(conn, "conv_a", "q")
    repo.touch(conn, conv_id, [{"id": "col_1", "name": "HR"}])
    _answer(conn, conv_id)
    conn.execute(
        "INSERT INTO documents (public_id, content_hash, title, filename, connector)"
        " VALUES ('doc_1', repeat('a', 64), 'Doc', 'f.pdf', 'pdf')"
    )

    got = repo.get(conn, "conv_a")
    (turn,) = repo.list_turns(conn, conv_id)

    assert (got.id, got.scope) == (conv_id, [{"id": "col_1", "name": "HR"}])
    assert turn.citations[0]["document_id"] == "doc_1" and turn.scope is None
    assert repo.indexed_document_ids(conn, ["doc_1", "doc_2"]) == {"doc_1"}
    assert repo.get(conn, "conv_missing") is None


def test_update_title_and_delete_keep_answers(conn):
    conv_id = repo.insert(conn, "conv_a", "old")
    _answer(conn, conv_id)
    before = repo.list_all(conn)[0].updated_at

    renamed = repo.update_title(conn, "conv_a", "new")

    assert renamed.title == "new" and renamed.updated_at > before
    assert repo.update_title(conn, "conv_missing", "x") is None
    assert repo.delete(conn, "conv_a") is True
    assert repo.delete(conn, "conv_a") is False
    (left,) = conn.execute("SELECT conversation_id FROM answers").fetchall()
    assert left == (None,)
