"""The sweep job: a real database and runner, a scripted model, fake embeddings."""

import time
from types import SimpleNamespace

import psycopg
import pytest
from fake_connectors import GoodConnector
from fake_jobs import FakeJobRunner
from fastapi.testclient import TestClient
from test_starter_questions_process import (
    ONE,
    THRESHOLD,
    TOP_K,
    _retriever,
    _run_row,
    _seed,
    _stored,
    _unit,
)

from plumbline.api.app import create_app
from plumbline.features.documents import service as documents_service
from plumbline.features.starter_questions import repo, service

pytestmark = pytest.mark.db

GOOD = f"{ONE} [1]"
VECTORS = {ONE: _unit(0)}


class Replies:
    """Answers each call from a list; an Exception in it is raised. Records calls."""

    def __init__(self, *replies, on_call=None):
        self.replies, self.on_call, self.calls = list(replies), on_call, 0

    def invoke(self, prompt):
        self.calls += 1
        if self.on_call:
            self.on_call(self.calls)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return SimpleNamespace(content=reply)


@pytest.fixture
def conn(migrate, database_url):
    migrate()
    with psycopg.connect(database_url, autocommit=True) as c:
        yield c


def _sweep(conn, model, progress=lambda done, total: None):
    return service.sweep(
        conn, model, _retriever(conn, VECTORS), THRESHOLD, TOP_K, progress
    )


def _wait(runner, job_id):
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        job = runner.status(job_id)
        if job["state"] in ("succeeded", "failed"):
            return job
        time.sleep(0.02)
    raise AssertionError("job did not finish")


def test_sweep_processes_newest_first_and_reports_progress(conn):
    old = _seed(conn, [0, 40, 80], "doc_old", "a")
    new = _seed(conn, [0, 40, 80], "doc_new", "b")
    order, progress = [], []
    model = Replies(
        GOOD, GOOD, on_call=lambda n: order.append(repo.next_unprocessed(conn).pk)
    )

    result = _sweep(conn, model, lambda *a: progress.append(a))

    assert order == [new, old]
    assert result == {"documents": 2, "generated": 2, "kept": 2}
    assert progress[0] == (0, 2) and progress[-1] == (2, 2)
    assert _run_row(conn, new) == (1, 1) and _run_row(conn, old) == (1, 1)


def test_a_document_added_during_the_run_is_processed_before_it_finishes(conn):
    _seed(conn, [0, 40, 80], "doc_a", "a")
    added = []

    def upload_during_first_call(n):
        if n == 1:
            added.append(_seed(conn, [0, 40, 80], "doc_b", "b"))

    model = Replies(GOOD, GOOD, on_call=upload_during_first_call)

    result = _sweep(conn, model)

    assert result["documents"] == 2
    assert _run_row(conn, added[0]) == (1, 1)
    assert repo.next_unprocessed(conn) is None


def test_an_empty_database_succeeds_with_zeros(conn):
    assert _sweep(conn, Replies()) == {"documents": 0, "generated": 0, "kept": 0}


def test_a_processed_document_with_zero_questions_is_never_sent_again(conn):
    doc = _seed(conn, [0, 40, 80])
    model = Replies("nothing usable")

    assert _sweep(conn, model) == {"documents": 1, "generated": 0, "kept": 0}
    assert _sweep(conn, model) == {"documents": 0, "generated": 0, "kept": 0}

    assert model.calls == 1 and _run_row(conn, doc) == (0, 0)


def test_a_model_error_fails_the_job_keeps_earlier_documents_and_a_second_sweep_retries_one(
    conn, job_runner, job_handlers, database_url
):
    old = _seed(conn, [0, 40, 80], "doc_old", "a")
    new = _seed(conn, [0, 40, 80], "doc_new", "b")
    model = Replies(GOOD, ConnectionError("model down at /secret/path"))
    job_handlers["starter_questions"] = lambda c, payload, progress: service.sweep(
        c, model, _retriever(c, VECTORS), THRESHOLD, TOP_K, progress
    )

    job = _wait(job_runner, job_runner.submit("starter_questions", {})[0])

    assert (job["state"], job["error"]) == ("failed", "job failed")
    assert _run_row(conn, new) == (1, 1)  # processed first, kept
    assert _run_row(conn, old) is None  # the failed one stays unprocessed
    assert repo.next_unprocessed(conn).pk == old

    retry = Replies(GOOD)
    job_handlers["starter_questions"] = lambda c, payload, progress: service.sweep(
        c, retry, _retriever(c, VECTORS), THRESHOLD, TOP_K, progress
    )
    job = _wait(job_runner, job_runner.submit("starter_questions", {})[0])

    assert job["state"] == "succeeded"
    assert job["result"] == {"documents": 1, "generated": 1, "kept": 1}
    assert retry.calls == 1
    assert [q for q, _ in _stored(conn)] == [ONE, ONE]


def test_the_app_registers_the_starter_questions_job(
    migrate, database_url, monkeypatch
):
    migrate()
    monkeypatch.setenv("DATABASE_URL", database_url)
    app = create_app()

    with TestClient(app):  # no documents, so no model is ever built
        runner = app.state.job_runner
        job = _wait(runner, runner.submit("starter_questions", {})[0])

    assert job["state"] == "succeeded"
    assert job["result"] == {"documents": 0, "generated": 0, "kept": 0}


class OneVector:
    """Embeds every text at the same point, so any question retrieves any chunk."""

    def embed_documents(self, texts):
        return [_unit(0)] * len(texts)


def test_a_failed_submit_leaves_the_document_for_the_next_sweep(conn):
    runner = FakeJobRunner(fail=RuntimeError("pool exhausted"))

    out = documents_service.upload(
        conn,
        b"Leave accrues monthly for every employee.",
        "leave.txt",
        {"good": GoodConnector()},
        OneVector(),
        runner,
    )

    assert out["created"] is True  # the upload succeeded although the submit failed
    assert runner.submitted == []
    doc = repo.next_unprocessed(conn)
    assert doc is not None and _run_row(conn, doc.pk) is None  # left unprocessed

    question = "How much leave accrues?"
    result = service.sweep(
        conn,
        Replies(f"{question} [1]"),
        _retriever(conn, {question: _unit(0)}),
        THRESHOLD,
        TOP_K,
        lambda done, total: None,
    )

    assert result == {"documents": 1, "generated": 1, "kept": 1}
    assert [q for q, _ in _stored(conn)] == [question]
    assert _run_row(conn, doc.pk) == (1, 1)
