"""The sweep job: a real database and runner, a scripted model, fake embeddings."""

import threading
import time
from types import SimpleNamespace

import httpx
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
from plumbline.features.data import service as data_service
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


def test_an_unreachable_model_fails_the_job_keeps_earlier_documents_and_a_second_sweep_retries_one(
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
        "m",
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


# --- failures: one document failing does not starve the rest ---------------------


class FailsOnBad:
    """Raises `exc` for the document whose passages say BAD; answers GOOD for the rest."""

    def __init__(self, exc=None):
        self.exc = exc or RuntimeError("boom at /secret/internal/path")
        self.calls = self.bad_calls = 0

    def invoke(self, prompt):
        self.calls += 1
        if "BAD" in prompt:
            self.bad_calls += 1
            raise self.exc
        return SimpleNamespace(content=GOOD)


def _seed_bad(conn, public_id="doc_bad", hash_="f"):
    doc = _seed(conn, [0, 40, 80], public_id, hash_)
    conn.execute(
        "UPDATE chunks SET text = 'BAD ' || text WHERE document_id = %s", (doc,)
    )
    return doc


def _state(conn, doc):
    """(failed_attempts, processed, generated, kept), or None without a row."""
    return conn.execute(
        "SELECT failed_attempts, processed_at IS NOT NULL, generated, kept"
        " FROM starter_question_runs WHERE document_id = %s",
        (doc,),
    ).fetchone()


def _rows(conn):
    return conn.execute(
        "SELECT document_id, failed_attempts, processed_at, generated, kept"
        " FROM starter_question_runs ORDER BY document_id"
    ).fetchall()


def test_a_failing_document_does_not_block_older_ones_and_the_job_succeeds(
    conn, job_runner, job_handlers
):
    older = [_seed(conn, [0, 40, 80], f"doc_{i}", str(i)) for i in (1, 2)]
    bad = _seed_bad(conn)  # newest, so it is tried first
    model = FailsOnBad()
    job_handlers["starter_questions"] = lambda c, payload, progress: service.sweep(
        c, model, _retriever(c, VECTORS), THRESHOLD, TOP_K, progress
    )

    job = _wait(job_runner, job_runner.submit("starter_questions", {})[0])

    assert job["state"] == "succeeded" and job["error"] is None
    assert job["result"] == {"documents": 3, "generated": 2, "kept": 2}
    assert [_state(conn, d) for d in older] == [(0, True, 1, 1)] * 2
    assert _state(conn, bad) == (1, False, 0, 0)
    assert model.bad_calls == 1  # one attempt in the job, not three


def test_a_document_is_skipped_after_three_failed_attempts_across_sweeps(conn, caplog):
    bad = _seed_bad(conn)
    model = FailsOnBad()

    for attempt in (1, 2):
        assert _sweep(conn, model) == {"documents": 1, "generated": 0, "kept": 0}
        assert _state(conn, bad) == (attempt, False, 0, 0)  # unprocessed, retryable
        assert repo.next_unprocessed(conn).pk == bad
    with caplog.at_level("ERROR"):
        assert _sweep(conn, model) == {"documents": 1, "generated": 0, "kept": 0}

    assert _state(conn, bad) == (3, True, 0, 0)
    assert repo.next_unprocessed(conn) is None
    assert any(r.exc_info and r.levelname == "ERROR" for r in caplog.records)
    assert model.bad_calls == 3

    assert _sweep(conn, model) == {"documents": 0, "generated": 0, "kept": 0}
    assert model.bad_calls == 3  # the fourth sweep made no model call for it


@pytest.mark.parametrize(
    "unreachable",
    [
        ConnectionError("down"),
        ConnectionRefusedError("refused"),
        ConnectionResetError("reset"),
        httpx.ConnectError("refused"),
        httpx.ConnectTimeout("timed out"),
    ],
    ids=lambda e: type(e).__name__,
)
def test_an_unreachable_model_fails_the_job_and_burns_no_attempt(
    conn, job_runner, job_handlers, unreachable
):
    a = _seed(conn, [0, 40, 80], "doc_a", "a")
    b = _seed(conn, [0, 40, 80], "doc_b", "b")
    conn.execute(
        "INSERT INTO starter_question_runs (document_id, failed_attempts) VALUES (%s, 2)",
        (a,),
    )
    before = _rows(conn)
    model = Replies(unreachable)
    job_handlers["starter_questions"] = lambda c, payload, progress: service.sweep(
        c, model, _retriever(c, VECTORS), THRESHOLD, TOP_K, progress
    )

    job = _wait(job_runner, job_runner.submit("starter_questions", {})[0])

    assert (job["state"], job["error"]) == ("failed", "job failed")
    assert _rows(conn) == before  # no count changed, no row written
    assert _state(conn, b) is None


def test_an_unreachable_embeddings_server_fails_the_job_and_burns_no_attempt(
    conn, job_runner, job_handlers
):
    """The real embeddings client raises a builtin ConnectionError caused by an
    httpx.ConnectError (observed with Ollama stopped and on a closed port)."""
    doc = _seed(conn, [0, 40, 80])

    class Down:
        def retrieve(self, question, scope, top_k):
            try:
                raise httpx.ConnectError("refused")
            except httpx.ConnectError as cause:
                raise ConnectionError("embeddings unreachable") from cause

    down = Down()

    job_handlers["starter_questions"] = lambda c, payload, progress: service.sweep(
        c, Replies(GOOD), down, THRESHOLD, TOP_K, progress
    )

    job = _wait(job_runner, job_runner.submit("starter_questions", {})[0])

    assert (job["state"], job["error"]) == ("failed", "job failed")
    assert _rows(conn) == [] and _state(conn, doc) is None


@pytest.mark.parametrize(
    "error",
    [
        ValueError("bad reply"),
        httpx.ReadTimeout("too slow for this document"),
        httpx.WriteTimeout("write timed out"),
        httpx.PoolTimeout("pool exhausted"),
        httpx.ReadError("reset mid-response"),
        httpx.WriteError("broken pipe"),
        httpx.RemoteProtocolError("closed early"),
    ],
    ids=lambda e: type(e).__name__,
)
def test_any_other_error_counts_against_the_document(conn, error):
    doc = _seed(conn, [0, 40, 80])

    out = _sweep(conn, Replies(error))

    assert out == {"documents": 1, "generated": 0, "kept": 0}
    assert _state(conn, doc) == (1, False, 0, 0)


def test_a_read_timeout_on_one_document_does_not_stop_the_job(
    conn, job_runner, job_handlers
):
    older = _seed(conn, [0, 40, 80], "doc_old", "a")
    slow = _seed_bad(conn)
    model = FailsOnBad(httpx.ReadTimeout("too slow for this document"))
    job_handlers["starter_questions"] = lambda c, payload, progress: service.sweep(
        c, model, _retriever(c, VECTORS), THRESHOLD, TOP_K, progress
    )

    job = _wait(job_runner, job_runner.submit("starter_questions", {})[0])

    assert job["state"] == "succeeded"
    assert job["result"] == {"documents": 2, "generated": 1, "kept": 1}
    assert _state(conn, slow) == (1, False, 0, 0)
    assert _state(conn, older) == (0, True, 1, 1)


def test_a_document_that_always_times_out_is_skipped_after_three_attempts(conn):
    slow = _seed_bad(conn)
    model = FailsOnBad(httpx.ReadTimeout("too slow for this document"))

    for _ in range(4):
        _sweep(conn, model)

    assert _state(conn, slow) == (3, True, 0, 0)
    assert model.bad_calls == 3


def test_a_failed_attempt_then_a_success_stores_the_questions_and_marks_it_processed(
    conn,
):
    doc = _seed(conn, [0, 40, 80])
    _sweep(conn, Replies(RuntimeError("first try fails")))
    assert _state(conn, doc) == (1, False, 0, 0) and _stored(conn) == []

    out = _sweep(conn, Replies(GOOD))

    assert out == {"documents": 1, "generated": 1, "kept": 1}
    assert [q for q, _ in _stored(conn)] == [ONE]
    assert _state(conn, doc) == (1, True, 1, 1)  # the failed attempt is remembered
    assert repo.next_unprocessed(conn) is None


def test_one_sweep_attempts_a_document_at_most_once(conn):
    bad = _seed_bad(conn)
    model = FailsOnBad()

    out = _sweep(conn, model)

    assert out == {"documents": 1, "generated": 0, "kept": 0}
    assert model.bad_calls == 1 and _state(conn, bad) == (1, False, 0, 0)


def test_a_failed_document_counts_as_done_in_progress(conn):
    _seed(conn, [0, 40, 80], "doc_ok", "a")
    _seed_bad(conn)
    progress = []

    _sweep(conn, FailsOnBad(), lambda *a: progress.append(a))

    assert progress[0] == (0, 2) and progress[-1] == (2, 2)


def test_a_document_uploaded_while_another_fails_is_still_picked_up(conn):
    _seed_bad(conn)
    added = []

    class Uploads(FailsOnBad):
        def invoke(self, prompt):
            if not added:
                added.append(_seed(conn, [0, 40, 80], "doc_late", "e"))
            return super().invoke(prompt)

    out = _sweep(conn, Uploads())

    assert out["documents"] == 2
    assert _state(conn, added[0]) == (0, True, 1, 1)


def test_a_failure_for_a_document_deleted_meanwhile_writes_nothing(conn):
    doc = _seed(conn, [0, 40, 80])

    class DeletesThenFails:
        def invoke(self, prompt):
            conn.execute("DELETE FROM documents WHERE id = %s", (doc,))
            raise RuntimeError("boom")

    out = _sweep(conn, DeletesThenFails())

    assert out["documents"] == 1
    assert _rows(conn) == []


def test_delete_everything_with_documents_during_a_job_neither_fails_it_nor_stores_questions(
    conn, job_runner, job_handlers
):
    _seed(conn, [0, 40, 80], "doc_old", "a")
    _seed(conn, [0, 40, 80], "doc_new", "b")  # newest, so it is in the model call
    in_call, release = threading.Event(), threading.Event()

    def on_call(n):
        in_call.set()
        assert release.wait(5)

    model = Replies(GOOD, GOOD, on_call=on_call)
    job_handlers["starter_questions"] = lambda c, payload, progress: service.sweep(
        c, model, _retriever(c, VECTORS), THRESHOLD, TOP_K, progress
    )
    job_id, _ = job_runner.submit("starter_questions", {})
    assert in_call.wait(5)

    counts = data_service.delete_everything(
        conn, data_service.CONFIRM_PHRASE, include_documents=True
    )
    release.set()
    job = _wait(job_runner, job_id)

    assert counts["documents"] == 2
    assert job["state"] == "succeeded" and job["error"] is None
    assert job["result"] == {"documents": 1, "generated": 1, "kept": 0}
    assert model.calls == 1  # the older document is gone before its turn
    assert _stored(conn) == [] and _rows(conn) == []
    assert conn.execute("SELECT count(*) FROM documents").fetchone() == (0,)


def test_has_unprocessed_is_false_with_no_documents(conn):
    assert service.has_unprocessed(conn) is False


def test_has_unprocessed_is_true_for_an_unprocessed_document(conn):
    _seed(conn, [0, 40, 80])

    assert service.has_unprocessed(conn) is True


def test_has_unprocessed_is_false_once_every_document_is_processed(conn):
    doc = _seed(conn, [0, 40, 80])
    conn.execute(
        "INSERT INTO starter_question_runs (document_id, processed_at, generated, kept)"
        " VALUES (%s, now(), 0, 0)",
        (doc,),
    )

    assert service.has_unprocessed(conn) is False


def test_has_unprocessed_is_true_for_failed_attempts_only(conn):
    doc = _seed(conn, [0, 40, 80])
    conn.execute(
        "INSERT INTO starter_question_runs (document_id, failed_attempts)"
        " VALUES (%s, 1)",
        (doc,),
    )

    assert service.has_unprocessed(conn) is True
