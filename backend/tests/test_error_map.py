"""One API test per mapped error: status and exact body, and no internals leak."""

import logging

import psycopg
import pytest
from fake_connectors import LEAK, PathLeakConnector
from fake_embeddings import FakeEmbeddings
from fake_jobs import FakeJobRunner
from fastapi.testclient import TestClient

from plumbline.api.app import app
from plumbline.api.deps import (
    get_conn,
    get_connectors,
    get_embeddings,
    get_job_runner,
    get_llm,
    get_retriever,
)
from plumbline.core.errors import INTERNALS
from plumbline.features.conversations import service
from plumbline.features.feedback.schemas import FeedbackRequest
from plumbline.features.feedback.service import record_answer, save_feedback

pytestmark = pytest.mark.db


@pytest.fixture
def client(migrate, database_url):
    migrate()

    def conn():
        with psycopg.connect(database_url, autocommit=True) as c:
            yield c

    app.dependency_overrides[get_conn] = conn
    app.dependency_overrides[get_embeddings] = FakeEmbeddings
    app.dependency_overrides[get_job_runner] = FakeJobRunner
    yield TestClient(app, raise_server_exceptions=False)
    app.dependency_overrides.clear()


def _no_internals(body: str):
    assert not INTERNALS.search(body)


def test_unsupported_file_type_415(client):
    r = client.post("/documents", files={"file": ("photo.png", b"\x89PNG")})

    assert r.status_code == 415
    assert r.json() == {
        "detail": "unsupported file type '.png'; supported: .docx, .pdf"
    }
    _no_internals(r.text)


def test_parse_error_422(client, caplog):
    with caplog.at_level(logging.WARNING):
        r = client.post("/documents", files={"file": ("bad.pdf", b"not a pdf")})

    assert r.status_code == 422
    assert r.json() == {"detail": "unreadable PDF"}
    _no_internals(r.text)
    exc = next(r.exc_info[1] for r in caplog.records if r.exc_info)
    assert type(exc.__cause__).__module__.startswith(("pdfplumber", "pdfminer"))


def test_corrupt_docx_422(client):
    r = client.post("/documents", files={"file": ("bad.docx", b"not a docx")})

    assert r.status_code == 422
    assert r.json() == {"detail": "unreadable DOCX"}
    _no_internals(r.text)


def test_parse_error_with_path_gets_fallback_422(client, caplog):
    app.dependency_overrides[get_connectors] = lambda: {"leak": PathLeakConnector()}

    with caplog.at_level(logging.WARNING):
        r = client.post("/documents", files={"file": ("a.leak", b"x")})

    assert r.status_code == 422
    assert r.json() == {"detail": "file could not be parsed"}
    assert LEAK in caplog.text


@pytest.mark.parametrize("method", ["post", "patch"])
def test_invalid_name_422(client, method):
    cid = client.post("/collections", json={"name": "a"}).json()["id"]
    path = "/collections" if method == "post" else f"/collections/{cid}"

    r = getattr(client, method)(path, json={"name": "  "})

    assert r.status_code == 422
    assert r.json() == {"detail": "name must be 1-100 characters"}


@pytest.mark.parametrize("method", ["post", "patch"])
def test_duplicate_name_409(client, method):
    client.post("/collections", json={"name": "HR"})
    cid = client.post("/collections", json={"name": "Other"}).json()["id"]
    path = "/collections" if method == "post" else f"/collections/{cid}"

    r = getattr(client, method)(path, json={"name": "hr"})

    assert r.status_code == 409
    assert r.json() == {"detail": "A collection with this name exists"}


def test_reason_required_422(client, database_url):
    result = {"answer": "x", "citations": [], "abstained": False}
    with psycopg.connect(database_url, autocommit=True) as db:
        pid = record_answer(
            db, "Wrong?", result, chat_model="m", embedding_model="e", threshold=0.3
        )
        save_feedback(
            db, FeedbackRequest(answer_id=pid, rating="down", reason="wrong_source")
        )
    uid = client.get("/unanswered").json()["items"][0]["id"]

    r = client.post(f"/unanswered/{uid}/dismiss", json={})

    assert r.status_code == 422
    assert r.json() == {"detail": "a reason is required for a Marked wrong question"}


def test_invalid_title_422(client, database_url):
    result = {"answer": "x", "citations": [], "abstained": True}
    with psycopg.connect(database_url, autocommit=True) as db:
        _, conv = service.record_turn(
            db, "Q?", result, threshold=0.3, chat_model="m", embedding_model="e"
        )

    r = client.patch(f"/conversations/{conv}", json={"title": "  "})

    assert r.status_code == 422
    assert r.json() == {"detail": "title must be 1-200 characters"}


def test_unavailable_503(client, database_url, monkeypatch):
    result = {"answer": "x", "citations": [], "abstained": True}
    with psycopg.connect(database_url, autocommit=True) as db:
        record_answer(
            db, "Refused?", result, chat_model="m", embedding_model="e", threshold=0.3
        )
    uid = client.get("/unanswered").json()["items"][0]["id"]

    def boom(retriever, llm, threshold):
        raise RuntimeError("model down SECRET")

    app.dependency_overrides[get_retriever] = lambda: None
    app.dependency_overrides[get_llm] = lambda: None
    monkeypatch.setattr("plumbline.features.unanswered.service.build_graph", boom)

    r = client.post(f"/unanswered/{uid}/recheck")

    assert r.status_code == 503
    assert r.json() == {"detail": "Re-check failed"}
    assert "SECRET" not in r.text
    _no_internals(r.text)
