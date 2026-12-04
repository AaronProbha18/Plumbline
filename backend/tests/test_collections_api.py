from pathlib import Path

import psycopg
import pytest
from fake_embeddings import FakeEmbeddings
from fake_jobs import FakeJobRunner
from fastapi.testclient import TestClient

from plumbline.api.app import app
from plumbline.api.deps import get_conn, get_embeddings, get_job_runner

pytestmark = pytest.mark.db

PDF = (
    Path(__file__).parents[2] / "evals/connectors/pdf/corpus/returns-policy.pdf"
).read_bytes()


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
    app.dependency_overrides[get_job_runner] = FakeJobRunner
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
    for r in (
        client.patch("/collections/col_nope", json={"name": "x"}),
        client.delete("/collections/col_nope"),
    ):
        assert r.status_code == 404
        assert r.json() == {"detail": "Collection not found"}


def test_delete_removes_the_collection_but_not_its_documents(client, db):
    cid = _create(client, "Gone")
    _document_in_all_collections(db)

    assert client.delete(f"/collections/{cid}").status_code == 204

    assert client.get("/collections").json() == []
    assert db.execute("SELECT count(*) FROM documents").fetchone() == (1,)
    assert client.delete(f"/collections/{cid}").status_code == 404


def _upload_ids(db):
    ids = []
    for h in "ab":
        db.execute(
            "INSERT INTO documents (public_id, content_hash, title, filename,"
            " connector) VALUES (%s, repeat(%s, 64), %s, 'f.pdf', 'pdf')",
            (f"doc_{h}", h, f"T{h}"),
        )
        ids.append(f"doc_{h}")
    return ids


def test_membership_is_idempotent_and_shows_on_documents(client, db):
    doc, other = _upload_ids(db)
    hr = _create(client, "HR Policies")
    onboarding = _create(client, "Onboarding")

    for _ in range(2):
        assert client.put(f"/collections/{hr}/documents/{doc}").status_code == 204
    assert client.put(f"/collections/{onboarding}/documents/{doc}").status_code == 204

    listed = {
        d["document_id"]: d["collections"] for d in client.get("/documents").json()
    }
    assert [c["name"] for c in listed[doc]] == ["HR Policies", "Onboarding"]
    assert listed[other] == []
    counts = {c["name"]: c["document_count"] for c in client.get("/collections").json()}
    assert counts == {"HR Policies": 1, "Onboarding": 1}

    for _ in range(2):
        assert client.delete(f"/collections/{hr}/documents/{doc}").status_code == 204
    after = {
        d["document_id"]: d["collections"] for d in client.get("/documents").json()
    }
    assert after[doc] == [{"id": onboarding, "name": "Onboarding"}]


def test_membership_404_for_either_unknown_id(client, db):
    (doc, _) = _upload_ids(db)
    cid = _create(client, "HR")

    for method in (client.put, client.delete):
        for path in (
            f"/collections/col_nope/documents/{doc}",
            f"/collections/{cid}/documents/doc_nope",
        ):
            r = method(path)
            assert r.status_code == 404
            assert r.json() == {"detail": "Not found"}


def test_counts_drop_when_a_document_is_deleted(client, db):
    doc, other = _upload_ids(db)
    cid = _create(client, "HR")
    client.put(f"/collections/{cid}/documents/{doc}")
    client.put(f"/collections/{cid}/documents/{other}")
    assert client.get("/collections").json()[0]["document_count"] == 2

    assert client.delete(f"/documents/{doc}").status_code == 204

    assert client.get("/collections").json()[0]["document_count"] == 1


def test_upload_into_a_collection_joins_it(client):
    cid = _create(client, "HR")

    r = client.post(
        "/documents",
        files={"file": ("a.pdf", PDF)},
        data={"collection_id": cid},
    )

    assert r.status_code == 201
    docs = client.get("/documents").json()
    assert docs[0]["collections"] == [{"id": cid, "name": "HR"}]
    assert client.get("/collections").json()[0]["document_count"] == 1


def test_duplicate_upload_adds_the_existing_document(client):
    first = client.post("/documents", files={"file": ("a.pdf", PDF)}).json()
    cid = _create(client, "HR")

    r = client.post(
        "/documents",
        files={"file": ("again.pdf", PDF)},
        data={"collection_id": cid},
    )

    assert r.status_code == 200 and r.json()["document_id"] == first["document_id"]
    assert client.get("/collections").json()[0]["document_count"] == 1


def test_unknown_collection_is_404_before_ingestion(client, db):
    r = client.post(
        "/documents",
        files={"file": ("a.pdf", PDF)},
        data={"collection_id": "col_nope"},
    )

    assert r.status_code == 404
    assert r.json() == {"detail": "Collection not found"}
    assert db.execute("SELECT count(*) FROM documents").fetchone() == (0,)


def test_samples_stay_unsorted(client, tmp_path, monkeypatch):
    _create(client, "HR")
    (tmp_path / "returns-policy.pdf").write_bytes(PDF)
    monkeypatch.setenv("PLUMBLINE_SAMPLES_DIR", str(tmp_path))

    assert client.post("/documents/samples").status_code == 200

    assert [d["collections"] for d in client.get("/documents").json()] == [[]]


def test_resolve_scope_drops_unknown_and_flags_empty(client, db):
    from plumbline.features.collections import service as collections

    empty, full = _create(client, "Empty"), _create(client, "Full")
    db.execute(
        "INSERT INTO documents (public_id, content_hash, title, filename, connector)"
        " VALUES ('doc_s', repeat('a', 64), 't', 'f.pdf', 'pdf')"
    )
    assert client.put(f"/collections/{full}/documents/doc_s").status_code == 204

    assert collections.resolve_scope(db, None) is None
    assert collections.resolve_scope(db, []) is None
    only_empty = collections.resolve_scope(db, [empty, "col_GONE"])
    assert only_empty["scope"] == [{"id": empty, "name": "Empty"}]
    assert only_empty["has_documents"] is False
    both = collections.resolve_scope(db, [full, empty])
    assert [s["name"] for s in both["scope"]] == ["Empty", "Full"]
    assert both["has_documents"] is True
