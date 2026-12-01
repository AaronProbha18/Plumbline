import psycopg
import pytest
from fastapi.testclient import TestClient

from plumbline.api.app import app, get_conn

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
    yield TestClient(app, raise_server_exceptions=False)
    app.dependency_overrides.clear()


def _create(client, name):
    r = client.post("/collections", json={"name": name})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def _document_in_all_collections(db):
    db.execute(
        "INSERT INTO documents (public_id, content_hash, title, filename, connector)"
        " VALUES ('doc_x', repeat('a', 64), 't', 'f.pdf', 'pdf')"
    )
    db.execute(
        "INSERT INTO document_collections (document_id, collection_id)"
        " SELECT d.id, c.id FROM documents d, collections c"
    )


def test_create_trims_and_lists_with_count(client):
    r = client.post("/collections", json={"name": "  HR Policies "})

    assert r.status_code == 201
    body = r.json()
    assert body["id"].startswith("col_")
    assert (body["name"], body["document_count"]) == ("HR Policies", 0)
    assert set(body) == {"id", "name", "document_count"}
    assert client.get("/collections").json() == [body]


def test_list_is_ordered_by_name_with_counts(client, db):
    _create(client, "b")
    a = _create(client, "A")
    db.execute(
        "INSERT INTO documents (public_id, content_hash, title, filename, connector)"
        " VALUES ('doc_x', repeat('a', 64), 't', 'f.pdf', 'pdf')"
    )
    db.execute(
        "INSERT INTO document_collections (document_id, collection_id)"
        " SELECT d.id, c.id FROM documents d, collections c WHERE c.public_id = %s",
        (a,),
    )

    rows = client.get("/collections").json()

    assert [(r["name"], r["document_count"]) for r in rows] == [("A", 1), ("b", 0)]


@pytest.mark.parametrize("name", ["", "   ", "x" * 101])
def test_invalid_name_is_422(client, name):
    cid = _create(client, "ok")

    assert client.post("/collections", json={"name": name}).status_code == 422
    assert client.patch(f"/collections/{cid}", json={"name": name}).status_code == 422


def test_name_of_100_characters_is_accepted(client):
    r = client.post("/collections", json={"name": " " + "x" * 100})

    assert r.status_code == 201


def test_duplicate_ignoring_case_is_409_without_details(client):
    _create(client, "HR Policies")
    other = _create(client, "Onboarding")

    create = client.post("/collections", json={"name": "hr policies"})
    rename = client.patch(f"/collections/{other}", json={"name": "HR POLICIES"})

    for r in (create, rename):
        assert r.status_code == 409
        assert "collections_name_lower" not in r.text
        assert "psycopg" not in r.text


def test_rename_returns_the_collection_and_may_keep_its_own_name(client):
    cid = _create(client, "hr")

    r = client.patch(f"/collections/{cid}", json={"name": " HR "})

    assert r.status_code == 200
    assert r.json() == {"id": cid, "name": "HR", "document_count": 0}


def test_unknown_id_is_404(client):
    assert client.patch("/collections/col_nope", json={"name": "x"}).status_code == 404
    assert client.delete("/collections/col_nope").status_code == 404


def test_delete_removes_the_collection_but_not_its_documents(client, db):
    cid = _create(client, "Gone")
    _document_in_all_collections(db)

    assert client.delete(f"/collections/{cid}").status_code == 204

    assert client.get("/collections").json() == []
    assert db.execute("SELECT count(*) FROM documents").fetchone() == (1,)
    assert client.delete(f"/collections/{cid}").status_code == 404
