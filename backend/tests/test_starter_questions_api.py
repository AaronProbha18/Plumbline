"""GET /starter-questions against a real database: scope, ordering, public ids only."""

import psycopg
import pytest
from fake_embeddings import FakeEmbeddings
from fastapi.testclient import TestClient

from plumbline.api.app import app
from plumbline.api.deps import get_conn, get_embeddings

pytestmark = pytest.mark.db


@pytest.fixture
def db(migrate, database_url):
    migrate()
    with psycopg.connect(database_url, autocommit=True) as c:
        yield c


@pytest.fixture
def client(db, database_url):
    def conn():
        with psycopg.connect(database_url, autocommit=True) as c:
            yield c

    app.dependency_overrides[get_conn] = conn
    app.dependency_overrides[get_embeddings] = FakeEmbeddings
    yield TestClient(app, raise_server_exceptions=False)
    app.dependency_overrides.clear()


def _doc(db, n, *questions, collections=()):
    """Document `doc_n` created n days after a fixed date, with its stored questions."""
    (pk,) = db.execute(
        "INSERT INTO documents (public_id, content_hash, title, filename, connector,"
        " created_at) VALUES (%s, md5(%s) || md5(%s), %s, 'f.pdf', 'pdf',"
        " timestamptz '2026-01-01' + make_interval(days => %s)) RETURNING id",
        (f"doc_{n}", str(n), str(n), f"Title {n}", n),
    ).fetchone()
    (chunk,) = db.execute(
        "INSERT INTO chunks (document_id, ordinal, text, locator, embedding)"
        " VALUES (%s, 0, 't', 'p. 1', %s::vector) RETURNING id",
        (pk, str([1.0] + [0.0] * 7)),
    ).fetchone()
    for q in questions:
        db.execute(
            "INSERT INTO starter_questions (document_id, chunk_id, question)"
            " VALUES (%s, %s, %s)",
            (pk, chunk, q),
        )
    for c in collections:
        db.execute(
            "INSERT INTO document_collections (document_id, collection_id)"
            " VALUES (%s, %s)",
            (pk, c),
        )
    return pk


def _collection(db, n):
    return db.execute(
        "INSERT INTO collections (public_id, name) VALUES (%s, %s) RETURNING id",
        (f"col_{n}", f"Collection {n}"),
    ).fetchone()[0]


def _ids(response):
    return [q["document_id"] for q in response.json()["questions"]]


def test_empty_when_nothing_is_stored(client):
    r = client.get("/starter-questions")

    assert r.status_code == 200 and r.json() == {"questions": []}


def test_at_most_three_from_different_documents_newest_first(client, db):
    for n in range(1, 6):
        _doc(db, n, f"Q{n}a?", f"Q{n}b?")

    for _ in range(5):
        r = client.get("/starter-questions")
        assert _ids(r) == ["doc_5", "doc_4", "doc_3"]


def test_a_document_without_questions_is_skipped(client, db):
    _doc(db, 1, "Old?")
    _doc(db, 2)  # newest, but nothing stored for it

    assert _ids(client.get("/starter-questions")) == ["doc_1"]


def test_the_question_is_picked_afresh_on_each_call(client, db):
    _doc(db, 1, "First?", "Second?")

    seen = {
        client.get("/starter-questions").json()["questions"][0]["question"]
        for _ in range(40)
    }

    assert seen == {"First?", "Second?"}


def test_each_question_carries_the_title_and_public_id_and_no_internal_id(client, db):
    _doc(db, 1, "Only?")

    (q,) = client.get("/starter-questions").json()["questions"]

    assert q == {
        "question": "Only?",
        "document_id": "doc_1",
        "document_title": "Title 1",
    }


def test_collection_scope_returns_only_that_collections_documents(client, db):
    hr, it = _collection(db, 1), _collection(db, 2)
    _doc(db, 1, "In HR?", collections=[hr])
    _doc(db, 2, "In IT?", collections=[it])
    _doc(db, 3, "Nowhere?")

    assert _ids(client.get("/starter-questions", params={"scope": "col_1"})) == [
        "doc_1"
    ]
    assert _ids(client.get("/starter-questions", params={"scope": "col_2"})) == [
        "doc_2"
    ]
    both = client.get("/starter-questions", params={"scope": ["col_1", "col_2"]})
    assert _ids(both) == ["doc_2", "doc_1"]


def test_a_document_in_two_collections_serves_both(client, db):
    a, b = _collection(db, 1), _collection(db, 2)
    _doc(db, 1, "Shared?", collections=[a, b])

    for scope in ("col_1", "col_2"):
        assert _ids(client.get("/starter-questions", params={"scope": scope})) == [
            "doc_1"
        ]
    both = client.get("/starter-questions", params={"scope": ["col_1", "col_2"]})
    assert _ids(both) == ["doc_1"]  # once, not once per collection


def test_unknown_scope_ids_give_an_empty_list(client, db):
    _doc(db, 1, "Q?")

    r = client.get("/starter-questions", params={"scope": ["col_nope", "col_gone"]})

    assert r.status_code == 200 and r.json() == {"questions": []}


def test_an_empty_scope_value_gives_an_empty_list(client, db):
    _doc(
        db, 1, "Q?"
    )  # `scope=` is an id like any other: unknown, so nothing is in scope

    r = client.get("/starter-questions", params={"scope": ""})

    assert r.status_code == 200 and r.json() == {"questions": []}


def test_an_unknown_id_next_to_a_known_one_is_dropped(client, db):
    hr = _collection(db, 1)
    _doc(db, 1, "In HR?", collections=[hr])
    _doc(db, 2, "Elsewhere?")

    r = client.get("/starter-questions", params={"scope": ["col_nope", "col_1"]})

    assert _ids(r) == ["doc_1"]


def test_an_empty_collection_gives_an_empty_list(client, db):
    _collection(db, 1)
    _doc(db, 1, "Q?")

    assert client.get("/starter-questions", params={"scope": "col_1"}).json() == {
        "questions": []
    }


def test_a_deleted_document_is_gone(client, db):
    _doc(db, 1, "Stays?")
    _doc(db, 2, "Goes?")

    assert client.delete("/documents/doc_2").status_code == 204

    assert _ids(client.get("/starter-questions")) == ["doc_1"]
    assert db.execute("SELECT count(*) FROM starter_questions").fetchone() == (1,)
