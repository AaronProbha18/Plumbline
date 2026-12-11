"""The shipped sample documents end to end, with a faked question-writing model:
index them, run the job, ask every stored question through the chat."""

import hashlib
import json
import re
import time
from pathlib import Path

import psycopg
import pytest
from fake_jobs import FakeJobRunner
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage

from plumbline.answering.retrieval import DEFAULT_TOP_K as TOP_K
from plumbline.api.app import app
from plumbline.api.deps import (
    get_conn,
    get_embeddings,
    get_job_runner,
    get_llm,
    make_retriever,
)
from plumbline.core.errors import INTERNALS
from plumbline.features.starter_questions import service
from plumbline.infra.jobs import FAILED

pytestmark = pytest.mark.db

CORPUS = Path(__file__).parents[2] / "evals" / "connectors" / "pdf" / "corpus"
THRESHOLD = 0.3
PASSAGE = re.compile(r"^\[(\d+)\] (.*)$", re.MULTILINE)
ABOUT = re.compile(r"passage that starts '(.*)'")


def _start(text: str) -> str:
    """The first line of a passage: what a question names its passage by."""
    return text.strip().splitlines()[0].strip()[:60]


def _vector(text: str) -> list[float]:
    """A fixed pseudo-random 8-dim vector per text."""
    digest = hashlib.sha256(text.encode()).digest()
    return [b / 255 - 0.5 for b in digest[:8]]


class SampleEmbeddings:
    """Indexed text gets its own vector; a question written about a passage gets that
    passage's vector, as a good embedding model would put them close."""

    def __init__(self):
        self.by_start = {}

    def embed_documents(self, texts):
        for t in texts:
            self.by_start[_start(t)] = _vector(t)
        return [_vector(t) for t in texts]

    def embed_query(self, text):
        found = ABOUT.search(text)
        return self.by_start[found.group(1)] if found else _vector(text)


class FakeWriter:
    """One question per numbered passage in the prompt, tagged with its number."""

    def invoke(self, prompt):
        lines = [
            f"What does the passage that starts '{_start(text)}' say? [{n}]"
            for n, text in PASSAGE.findall(prompt)
        ]
        return AIMessage("\n".join(lines))


class CitingChat:
    def invoke(self, prompt):
        return AIMessage("It is covered in the documents [c1].")


@pytest.fixture
def db(migrate, database_url):
    migrate()
    with psycopg.connect(database_url, autocommit=True) as c:
        yield c


@pytest.fixture
def client(db, database_url, monkeypatch):
    monkeypatch.setenv("PLUMBLINE_ABSTAIN_THRESHOLD", str(THRESHOLD))
    monkeypatch.setenv("PLUMBLINE_SAMPLES_DIR", str(CORPUS))
    embeddings, runner = SampleEmbeddings(), FakeJobRunner()

    def conn():
        with psycopg.connect(database_url, autocommit=True) as c:
            yield c

    app.dependency_overrides[get_conn] = conn
    app.dependency_overrides[get_embeddings] = lambda: embeddings
    app.dependency_overrides[get_llm] = CitingChat
    app.dependency_overrides[get_job_runner] = lambda: runner
    c = TestClient(app, raise_server_exceptions=False)
    c.embeddings, c.runner = embeddings, runner
    yield c
    app.dependency_overrides.clear()


def _ask(client, question):
    r = client.post("/chat", json={"messages": [{"role": "user", "content": question}]})
    assert r.status_code == 200
    return {
        name.removeprefix("event: "): json.loads(data.removeprefix("data: "))
        for name, data in (b.split("\n") for b in r.text.strip().split("\n\n"))
    }


def test_every_stored_sample_question_is_answered_with_citations(client, db):
    assert client.post("/documents/samples").status_code == 200
    assert client.runner.submitted == [("starter_questions", {})]
    sample_count = db.execute("SELECT count(*) FROM documents").fetchone()[0]
    assert sample_count == 4

    result = service.sweep(
        db,
        FakeWriter(),
        make_retriever(db, client.embeddings, model=None),
        THRESHOLD,
        TOP_K,
        lambda done, total: None,
    )

    stored = [r[0] for r in db.execute("SELECT question FROM starter_questions")]
    assert result["documents"] == sample_count
    assert result["kept"] == len(stored) > 0
    assert (
        db.execute(
            "SELECT max(n) FROM (SELECT count(*) n FROM starter_questions"
            " GROUP BY document_id) t"
        ).fetchone()[0]
        <= 3
    )
    for question in stored:
        assert not INTERNALS.search(question)
        events = _ask(client, question)
        assert "abstain" not in events, question
        assert events["citations"]["citations"], question


def test_the_job_error_text_holds_no_internals(db, job_runner, job_handlers):
    class Down:
        def invoke(self, prompt):
            raise ConnectionError(r"C:\Users\x\model.sock: /var/run/model refused")

    emb = SampleEmbeddings()
    db.execute(
        "INSERT INTO documents (public_id, content_hash, title, filename, connector)"
        " VALUES ('doc_A', repeat('a', 64), 'A', 'a.pdf', 'pdf')"
    )
    doc = db.execute("SELECT id FROM documents").fetchone()[0]
    db.execute(
        "INSERT INTO chunks (document_id, ordinal, text, locator, embedding)"
        " VALUES (%s, 0, 'text', 'p. 1', %s::vector)",
        (doc, str(_vector("text"))),
    )
    job_handlers["starter_questions"] = lambda conn, payload, progress: service.sweep(
        conn, Down(), make_retriever(conn, emb, model=None), THRESHOLD, TOP_K, progress
    )

    job_id, _ = job_runner.submit("starter_questions", {})
    deadline = time.monotonic() + 10
    while job_runner.status(job_id)["state"] in ("queued", "running"):
        assert time.monotonic() < deadline
        time.sleep(0.02)
    job = job_runner.status(job_id)

    assert job["state"] == "failed"
    assert job["error"] == FAILED and not INTERNALS.search(job["error"])
