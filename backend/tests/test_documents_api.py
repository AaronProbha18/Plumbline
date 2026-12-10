import json
import logging
import re
import threading
import time
from pathlib import Path

import psycopg
import pytest
from fake_connectors import LEAK, GoodConnector, PathLeakConnector
from fake_embeddings import FailingEmbeddings, FakeEmbeddings
from fake_jobs import FakeJobRunner
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage

from plumbline.api.app import app
from plumbline.api.deps import (
    get_conn,
    get_connectors,
    get_embeddings,
    get_job_runner,
    get_llm,
)
from plumbline.core.errors import INTERNALS
from plumbline.core.retrieval import Scope
from plumbline.infra.pgvector import PgVectorRetriever

pytestmark = pytest.mark.db

EVALS = Path(__file__).parents[2] / "evals" / "connectors"
PDF = (EVALS / "pdf" / "corpus" / "returns-policy.pdf").read_bytes()
DOCX = (EVALS / "docx" / "corpus" / "employee-handbook.docx").read_bytes()
DOC_ID = re.compile(r"^doc_[0-9A-HJKMNP-TV-Z]{26}$")


@pytest.fixture
def runner():
    return FakeJobRunner()


@pytest.fixture
def client(migrate, database_url, runner):
    migrate()

    def conn():
        with psycopg.connect(database_url, autocommit=True) as c:
            yield c

    app.dependency_overrides[get_conn] = conn
    app.dependency_overrides[get_embeddings] = FakeEmbeddings
    app.dependency_overrides[get_job_runner] = lambda: runner
    yield TestClient(app, raise_server_exceptions=False)
    app.dependency_overrides.clear()


def _upload(client, name, data):
    return client.post("/documents", files={"file": (name, data)})


def test_pdf_upload_201(client):
    r = _upload(client, "returns.pdf", PDF)

    assert r.status_code == 201
    body = r.json()
    assert body["connector"] == "pdf" and body["chunks"] > 0 and body["created"] is True
    assert DOC_ID.match(body["document_id"])


def test_docx_upload_201(client):
    r = _upload(client, "handbook.docx", DOCX)

    assert r.status_code == 201
    assert r.json()["connector"] == "docx" and r.json()["chunks"] > 0


def test_duplicate_upload_200(client):
    first = _upload(client, "a.pdf", PDF).json()

    r = _upload(client, "renamed.pdf", PDF)

    assert r.status_code == 200
    assert r.json()["document_id"] == first["document_id"]
    assert r.json()["created"] is False


def test_embedding_failure_500_stores_nothing(client):
    app.dependency_overrides[get_embeddings] = FailingEmbeddings

    r = _upload(client, "a.pdf", PDF)

    assert r.status_code == 500
    assert client.get("/documents").json() == []


def test_png_415_names_types(client):
    r = _upload(client, "photo.png", b"\x89PNG\r\n")

    assert r.status_code == 415
    assert ".docx, .pdf" in r.json()["detail"]


def test_rejections_work_without_a_model_configured(client, monkeypatch):
    del app.dependency_overrides[get_embeddings]
    monkeypatch.delenv("PLUMBLINE_EMBEDDINGS", raising=False)

    assert _upload(client, "photo.png", b"\x89PNG").status_code == 415
    assert _upload(client, "bad.pdf", b"not a pdf").status_code == 422


def test_corrupt_pdf_422_stores_nothing(client):
    r = _upload(client, "bad.pdf", b"not a pdf")

    assert r.status_code == 422
    assert client.get("/documents").json() == []


def test_list_documents(client):
    _upload(client, "a.pdf", PDF)
    _upload(client, "b.docx", DOCX)

    docs = client.get("/documents").json()

    assert len(docs) == 2
    assert all(DOC_ID.match(d["document_id"]) for d in docs)
    assert all(
        set(d) == {"document_id", "title", "connector", "created_at", "collections"}
        for d in docs
    )


def _chunk_count(database_url):
    with psycopg.connect(database_url) as c:
        return c.execute("SELECT count(*) FROM chunks").fetchone()[0]


def test_delete_document_204_removes_document_and_chunks(client, database_url):
    gone = _upload(client, "a.pdf", PDF).json()
    kept = _upload(client, "b.docx", DOCX).json()

    r = client.delete(f"/documents/{gone['document_id']}")

    assert r.status_code == 204 and r.content == b""
    assert [d["document_id"] for d in client.get("/documents").json()] == [
        kept["document_id"]
    ]
    assert _chunk_count(database_url) == kept["chunks"]


def test_delete_clears_the_documents_passages_from_saved_answers(client, database_url):
    gone = _upload(client, "a.pdf", PDF).json()["document_id"]
    kept = _upload(client, "b.docx", DOCX).json()["document_id"]
    cites = [
        {"id": "c1", "document_id": gone, "title": "A", "locator": "p. 1", "text": "x"},
        {"id": "c2", "document_id": kept, "title": "B", "locator": "p. 2", "text": "y"},
    ]
    with psycopg.connect(database_url, autocommit=True) as c:
        c.execute(
            "INSERT INTO answers (public_id, question, answer, abstained, citations,"
            " chat_model, embedding_model, abstain_threshold)"
            " VALUES ('ans_x', 'q', 'a', false, %s::jsonb, 'm', 'e', 0.3)",
            (json.dumps(cites),),
        )

        assert client.delete(f"/documents/{gone}").status_code == 204

        (saved,) = c.execute("SELECT citations FROM answers").fetchone()
    assert saved == [{k: v for k, v in cites[0].items() if k != "text"}, cites[1]]


def test_delete_unknown_and_repeat_404(client):
    missing = client.delete("/documents/doc_" + "0" * 26)
    doc = _upload(client, "a.pdf", PDF).json()
    assert client.delete(f"/documents/{doc['document_id']}").status_code == 204

    again = client.delete(f"/documents/{doc['document_id']}")

    assert missing.status_code == again.status_code == 404
    assert missing.json() == again.json() == {"detail": "Document not found"}


def test_reupload_after_delete_201(client):
    doc = _upload(client, "a.pdf", PDF).json()
    client.delete(f"/documents/{doc['document_id']}")

    r = _upload(client, "a.pdf", PDF)

    assert r.status_code == 201 and r.json()["created"] is True


class KeywordEmbeddings:
    """'zebra' texts and queries share one axis; everything else is orthogonal to it."""

    def _vector(self, text):
        return (
            [1.0, 0.0] + [0.0] * 6
            if "zebra" in text.lower()
            else [0.0, 1.0] + [0.0] * 6
        )

    def embed_documents(self, texts):
        return [self._vector(t) for t in texts]

    def embed_query(self, text):
        return self._vector(text)


class ScriptedLLM:
    def __init__(self):
        self.calls = 0

    def invoke(self, prompt):
        self.calls += 1
        return AIMessage("Zebras sleep standing up [c1].")


def _ask(client, question):
    r = client.post("/chat", json={"messages": [{"role": "user", "content": question}]})
    return [
        (name.removeprefix("event: "), json.loads(data.removeprefix("data: ")))
        for name, data in (b.split("\n") for b in r.text.strip().split("\n\n"))
    ]


def test_deleted_document_is_never_retrieved_or_cited(client, database_url):
    llm = ScriptedLLM()
    app.dependency_overrides[get_embeddings] = KeywordEmbeddings
    app.dependency_overrides[get_connectors] = lambda: {"good": GoodConnector()}
    app.dependency_overrides[get_llm] = lambda: llm
    zebra = _upload(client, "zebras.txt", b"Zebras sleep standing up.").json()
    _upload(client, "other.txt", b"Invoices are due in 30 days.")

    before = _ask(client, "How do zebras sleep?")
    assert [
        c["document_id"] for n, d in before if n == "citations" for c in d["citations"]
    ] == [zebra["document_id"]]
    assert llm.calls == 1

    assert client.delete(f"/documents/{zebra['document_id']}").status_code == 204

    after = _ask(client, "How do zebras sleep?")
    assert [n for n, _ in after] == ["abstain", "done"]
    assert llm.calls == 1  # best remaining score is below the threshold
    with psycopg.connect(database_url) as conn:
        hits = PgVectorRetriever(conn, KeywordEmbeddings(), model=None).retrieve(
            "zebra", Scope(), 5
        )
    assert zebra["document_id"] not in {h.document_id for h in hits}


def _samples(
    tmp_path, monkeypatch, names=("returns-policy.pdf", "employee-handbook.pdf")
):
    for name in names:
        (tmp_path / name).write_bytes((EVALS / "pdf" / "corpus" / name).read_bytes())
    monkeypatch.setenv("PLUMBLINE_SAMPLES_DIR", str(tmp_path))


def test_samples_all_indexed(client, tmp_path, monkeypatch):
    _samples(tmp_path, monkeypatch)

    r = client.post("/documents/samples")

    assert r.status_code == 200
    body = r.json()
    assert [i["filename"] for i in body["indexed"]] == [
        "employee-handbook.pdf",
        "returns-policy.pdf",
    ]
    assert all(i["created"] for i in body["indexed"]) and body["failed"] == []
    listed = {d["document_id"] for d in client.get("/documents").json()}
    assert listed == {i["document_id"] for i in body["indexed"]}


def test_samples_idempotent(client, tmp_path, monkeypatch, database_url):
    _samples(tmp_path, monkeypatch)
    client.post("/documents/samples")
    with psycopg.connect(database_url) as c:
        before = c.execute("SELECT count(*) FROM chunks").fetchone()[0]

    r = client.post("/documents/samples")

    assert not any(i["created"] for i in r.json()["indexed"])
    assert len(client.get("/documents").json()) == 2
    with psycopg.connect(database_url) as c:
        assert c.execute("SELECT count(*) FROM chunks").fetchone()[0] == before


def test_samples_corrupt_file_in_failed(client, tmp_path, monkeypatch):
    _samples(tmp_path, monkeypatch, ("returns-policy.pdf",))
    (tmp_path / "broken.pdf").write_bytes(b"not a pdf")

    r = client.post("/documents/samples")

    assert r.status_code == 200
    body = r.json()
    assert [f["filename"] for f in body["failed"]] == ["broken.pdf"]
    assert body["failed"][0]["reason"]
    assert not INTERNALS.search(body["failed"][0]["reason"])
    assert [i["filename"] for i in body["indexed"]] == ["returns-policy.pdf"]


def test_samples_path_in_parse_error_gets_fallback_reason(
    client, tmp_path, monkeypatch, caplog
):
    monkeypatch.setenv("PLUMBLINE_SAMPLES_DIR", str(tmp_path))
    (tmp_path / "a.leak").write_bytes(b"x")
    app.dependency_overrides[get_connectors] = lambda: {"leak": PathLeakConnector()}

    with caplog.at_level(logging.WARNING):
        r = client.post("/documents/samples")

    assert r.status_code == 200
    assert r.json()["failed"] == [
        {"filename": "a.leak", "reason": "file could not be parsed"}
    ]
    assert LEAK in caplog.text


def test_samples_dir_missing_404(client, tmp_path, monkeypatch, caplog):
    missing = tmp_path / "nope"
    monkeypatch.setenv("PLUMBLINE_SAMPLES_DIR", str(missing))

    with caplog.at_level(logging.WARNING):
        r = client.post("/documents/samples")

    assert r.status_code == 404
    assert r.json() == {"detail": "samples directory not found"}
    assert not INTERNALS.search(r.text)
    assert str(missing) in caplog.text


def test_upload_submits_the_starter_questions_job_for_a_new_document_only(
    client, runner
):
    _upload(client, "a.pdf", PDF)
    _upload(client, "again.pdf", PDF)  # same bytes: created false
    _upload(client, "b.docx", DOCX)

    assert runner.submitted == [("starter_questions", {})] * 2


def test_samples_submit_the_job_once(client, runner, tmp_path, monkeypatch):
    _samples(tmp_path, monkeypatch)

    client.post("/documents/samples")
    client.post("/documents/samples")  # everything already indexed

    assert runner.submitted == [("starter_questions", {})]


def test_upload_returns_with_the_job_queued_not_finished(
    client, job_runner, job_handlers, database_url
):
    release = threading.Event()

    def blocked(conn, payload, progress):
        release.wait(10)
        return {}

    job_handlers["starter_questions"] = blocked
    app.dependency_overrides[get_job_runner] = lambda: job_runner
    try:
        r = _upload(client, "a.pdf", PDF)
        with psycopg.connect(database_url) as c:
            states = c.execute(
                "SELECT state FROM jobs WHERE kind = 'starter_questions'"
            ).fetchall()
        assert r.status_code == 201
        assert states in ([("queued",)], [("running",)])
    finally:
        release.set()
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        with psycopg.connect(database_url) as c:
            if c.execute("SELECT state FROM jobs").fetchone() == ("succeeded",):
                return
        time.sleep(0.02)
    raise AssertionError("job never finished")


def _stored(database_url):
    with psycopg.connect(database_url) as conn:
        return conn.execute(
            "SELECT filename, embedding_model FROM documents"
        ).fetchall()


def test_upload_records_the_configured_model(client, monkeypatch, database_url):
    monkeypatch.setenv("PLUMBLINE_EMBEDDINGS", "fake:model-a")

    _upload(client, "a.pdf", PDF)

    assert _stored(database_url) == [("a.pdf", "fake:model-a")]


def test_upload_is_refused_on_a_mismatch_and_stores_nothing(
    client, monkeypatch, database_url, runner
):
    monkeypatch.setenv("PLUMBLINE_EMBEDDINGS", "fake:model-a")
    _upload(client, "a.pdf", PDF)
    monkeypatch.setenv("PLUMBLINE_EMBEDDINGS", "fake:model-b")
    runner.submitted.clear()

    r = _upload(client, "b.docx", DOCX)

    assert r.status_code == 409
    body = r.json()
    assert list(body) == ["detail", "code"]
    assert body["code"] == "embedding_model_mismatch"
    assert "fake:model-a" in body["detail"] and "fake:model-b" in body["detail"]
    assert "PLUMBLINE_EMBEDDINGS" in body["detail"]
    assert "delete the documents and upload them again" in body["detail"]
    assert _stored(database_url) == [("a.pdf", "fake:model-a")]
    assert runner.submitted == []


def test_samples_are_refused_on_a_mismatch(client, tmp_path, monkeypatch, database_url):
    monkeypatch.setenv("PLUMBLINE_EMBEDDINGS", "fake:model-a")
    _upload(client, "a.pdf", PDF)
    monkeypatch.setenv("PLUMBLINE_EMBEDDINGS", "fake:model-b")
    _samples(tmp_path, monkeypatch)

    r = client.post("/documents/samples")

    assert r.status_code == 409
    assert r.json()["code"] == "embedding_model_mismatch"
    assert _stored(database_url) == [("a.pdf", "fake:model-a")]


def test_a_mismatch_does_not_block_listing_or_deleting(client, monkeypatch):
    monkeypatch.setenv("PLUMBLINE_EMBEDDINGS", "fake:model-a")
    doc = _upload(client, "a.pdf", PDF).json()["document_id"]
    monkeypatch.setenv("PLUMBLINE_EMBEDDINGS", "fake:model-b")

    assert client.get("/documents").status_code == 200
    assert client.delete(f"/documents/{doc}").status_code == 204
    assert (
        _upload(client, "b.docx", DOCX).status_code == 201
    )  # the library is empty again


def _set_models(database_url, models):
    with psycopg.connect(database_url, autocommit=True) as conn:
        for i, model in enumerate(models):
            conn.execute(
                "INSERT INTO documents (public_id, content_hash, title, filename,"
                " connector, embedding_model)"
                " VALUES (%s, repeat(%s, 64), 't', 'f.pdf', 'pdf', %s)",
                (f"doc_{i}", str(i), model),
            )


@pytest.mark.parametrize(
    ("models", "configured", "expected"),
    [
        (
            ["fake:a", None, None],
            "fake:b",
            {
                "status": "mismatch",
                "configured": "fake:b",
                "indexed": ["fake:a"],
                "unrecorded": 2,
                "pending_documents": 3,
                "re_embed_job_id": None,
            },
        ),
        (
            ["fake:a", "fake:a"],
            "fake:a",
            {
                "status": "ok",
                "configured": "fake:a",
                "indexed": ["fake:a"],
                "unrecorded": 0,
                "pending_documents": 0,
                "re_embed_job_id": None,
            },
        ),
        (
            ["fake:b", "fake:a"],
            "fake:a",
            {
                "status": "mismatch",
                "configured": "fake:a",
                "indexed": ["fake:a", "fake:b"],
                "unrecorded": 0,
                "pending_documents": 1,
                "re_embed_job_id": None,
            },
        ),
        (
            [],
            "fake:a",
            {
                "status": "ok",
                "configured": "fake:a",
                "indexed": [],
                "unrecorded": 0,
                "pending_documents": 0,
                "re_embed_job_id": None,
            },
        ),
        (
            [None],
            "fake:a",
            {
                "status": "ok",
                "configured": "fake:a",
                "indexed": [],
                "unrecorded": 1,
                "pending_documents": 1,
                "re_embed_job_id": None,
            },
        ),
        (
            ["fake:a"],
            None,
            {
                "status": "ok",
                "configured": None,
                "indexed": ["fake:a"],
                "unrecorded": 0,
                "pending_documents": 0,
                "re_embed_job_id": None,
            },
        ),
    ],
    ids=[
        "mismatch with unrecorded",
        "match",
        "mixed library",
        "empty",
        "only unrecorded",
        "no model configured",
    ],
)
def test_embedding_status(
    client, monkeypatch, database_url, models, configured, expected
):
    if configured:
        monkeypatch.setenv("PLUMBLINE_EMBEDDINGS", configured)
    else:
        monkeypatch.delenv("PLUMBLINE_EMBEDDINGS", raising=False)
    _set_models(database_url, models)

    r = client.get("/models/embeddings/status")

    assert r.status_code == 200
    assert r.json() == expected


def test_embedding_status_calls_no_model(client, monkeypatch):
    monkeypatch.setenv("PLUMBLINE_EMBEDDINGS", "fake:a")
    app.dependency_overrides[get_embeddings] = FailingEmbeddings

    assert client.get("/models/embeddings/status").status_code == 200


def test_embedding_status_reports_the_active_re_embed_job(
    client, monkeypatch, database_url
):
    monkeypatch.setenv("PLUMBLINE_EMBEDDINGS", "fake:b")
    _set_models(database_url, ["fake:a"])
    with psycopg.connect(database_url, autocommit=True) as conn:
        conn.execute(
            "INSERT INTO jobs (public_id, kind, state, payload)"
            " VALUES ('job_r', 're_embed', 'running', '{}'),"
            " ('job_old', 're_embed', 'succeeded', '{}')"
        )

    body = client.get("/models/embeddings/status").json()

    assert (body["pending_documents"], body["re_embed_job_id"]) == (1, "job_r")
