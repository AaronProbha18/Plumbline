"""Re-embedding: the dimension probe and the `re_embed` job, on a real database."""

import threading
import time

import psycopg
import pytest
from fake_connectors import GoodConnector
from fake_embeddings import FakeEmbeddings
from fake_jobs import FakeJobRunner
from fastapi.testclient import TestClient

from plumbline.api.app import _re_embed_handler, app
from plumbline.api.deps import get_conn, get_embeddings, get_job_runner
from plumbline.core.errors import (
    EmbeddingDimensionMismatch,
    EmbeddingModelMismatch,
    EmbeddingProviderUnavailable,
    JobFailed,
)
from plumbline.core.retrieval import Scope
from plumbline.core.settings import Settings
from plumbline.features.documents import repo, service
from plumbline.features.feedback.service import record_answer
from plumbline.ingest.pipeline import ingest

pytestmark = pytest.mark.db


@pytest.fixture
def conn(migrate, database_url):
    migrate()
    with psycopg.connect(database_url, autocommit=True) as c:
        yield c


def _seed_row(conn):
    (doc,) = conn.execute(
        "INSERT INTO documents (public_id, content_hash, title, filename, connector)"
        " VALUES ('doc_a', repeat('a', 64), 't', 'f.pdf', 'pdf') RETURNING id"
    ).fetchone()
    conn.execute(
        "INSERT INTO chunks (document_id, ordinal, text, locator, embedding)"
        " VALUES (%s, 0, 'x', 'p. 1', '[0,0,0,0,0,0,0,1]')",
        (doc,),
    )


def test_the_column_dimension_is_its_type_modifier(conn):
    assert repo.column_dimension(conn) == 8  # the test schema is vector(8)


@pytest.mark.parametrize("rows", [0, 1], ids=["empty table", "one row"])
def test_a_matching_dimension_submits_the_job(conn, rows):
    if rows:
        _seed_row(conn)
    runner = FakeJobRunner()

    assert service.start_re_embed(conn, runner, FakeEmbeddings(dim=8), B) == (
        "job_x",
        True,
    )
    assert runner.submitted == [("re_embed", {})]


@pytest.mark.parametrize("rows", [0, 1], ids=["empty table", "one row"])
def test_a_different_dimension_is_refused_and_changes_nothing(conn, rows):
    if rows:
        _seed_row(conn)
    runner = FakeJobRunner()

    with pytest.raises(EmbeddingDimensionMismatch) as err:
        service.start_re_embed(conn, runner, FakeEmbeddings(dim=4), B)

    assert str(err.value) == (
        "The configured embedding model makes 4-dimension vectors, but the index"
        " stores 8. Changing the dimension needs a migration."
    )
    assert runner.submitted == []
    assert conn.execute("SELECT count(*) FROM jobs").fetchone() == (0,)
    stored = conn.execute("SELECT embedding::text FROM chunks").fetchall()
    assert stored == ([("[0,0,0,0,0,0,0,1]",)] if rows else [])


A, B = "ollama:model-a", "ollama:model-b"


class Hooked(FakeEmbeddings):
    """FakeEmbeddings that runs `on_call(n, texts)` before each embed_documents call."""

    def __init__(self, on_call=None, dim=8):
        super().__init__(dim)
        self.on_call, self.texts, self.attempts = on_call, [], 0

    def embed_documents(self, texts):
        self.texts += texts
        self.attempts += 1
        if self.on_call:
            self.on_call(self.attempts, texts)
        return super().embed_documents(texts)


def _doc(conn, name, texts, model=A):
    """A document on `model` with chunks holding the old vector `[0..0, 1]`."""
    (pk,) = conn.execute(
        "INSERT INTO documents (public_id, content_hash, title, filename, connector,"
        " embedding_model) VALUES (%s, %s, 't', 'f.pdf', 'pdf', %s) RETURNING id",
        (name, name.ljust(64, "x"), model),
    ).fetchone()
    for n, text in enumerate(texts):
        conn.execute(
            "INSERT INTO chunks (document_id, ordinal, text, locator, embedding)"
            " VALUES (%s, %s, %s, 'p. 1', '[0,0,0,0,0,0,0,1]')",
            (pk, n, text),
        )
    return pk


def _run(conn, embeddings, progress=lambda done, total: None):
    return service.re_embed(conn, {}, embeddings=embeddings, model=B, progress=progress)


def _state(conn):
    """{public_id: (model, [(chunk id, vector text)])}."""
    out = {}
    for public_id, model, chunk_id, vector in conn.execute(
        "SELECT d.public_id, d.embedding_model, c.id, c.embedding::text"
        " FROM documents d JOIN chunks c ON c.document_id = d.id"
        " ORDER BY d.id, c.ordinal"
    ):
        out.setdefault(public_id, (model, []))[1].append((chunk_id, vector))
    return out


OLD = "[0,0,0,0,0,0,0,1]"


def test_a_to_b_updates_vectors_in_place_and_keeps_starter_questions(conn):
    pk = _doc(conn, "doc_a", ["one", "three"])
    _doc(conn, "doc_b", ["four"])
    chunk_ids = [c for (c,) in conn.execute("SELECT id FROM chunks ORDER BY id")]
    conn.execute(
        "INSERT INTO starter_questions (document_id, chunk_id, question)"
        " VALUES (%s, %s, 'q?')",
        (pk, chunk_ids[0]),
    )
    progress = []

    result = _run(conn, FakeEmbeddings(), lambda *a: progress.append(a))

    assert result == {"re_embedded": 2, "failed": []}
    assert progress == [(0, 2), (1, 2), (2, 2)]
    state = _state(conn)
    assert [state[d][0] for d in ("doc_a", "doc_b")] == [B, B]
    assert [c for d in state.values() for c, _ in d[1]] == chunk_ids
    rest = ",0.5,0.5,0.5,0.5,0.5,0.5,0.5]"  # FakeEmbeddings: [len(text) % 7, 0.5 ...]
    assert [v for _, v in state["doc_a"][1]] == [f"[3{rest}", f"[5{rest}"]
    assert [v for _, v in state["doc_b"][1]] == [f"[4{rest}"]
    assert conn.execute("SELECT count(*) FROM starter_questions").fetchone() == (1,)
    assert service.re_embed(  # nothing left: a second run does no work
        conn, {}, embeddings=Hooked(), model=B, progress=lambda *a: None
    ) == {"re_embedded": 0, "failed": []}


class _Interrupted(Exception):
    """Stands in for the runner stopping a job at its next progress call."""


def test_an_interrupt_leaves_each_document_whole_and_a_rerun_takes_the_rest(conn):
    _doc(conn, "doc_a", ["one"])
    _doc(conn, "doc_b", ["two"])

    def stop(done, total):
        if done == 1:
            raise _Interrupted

    with pytest.raises(_Interrupted):
        _run(conn, FakeEmbeddings(), stop)

    state = _state(conn)
    assert state["doc_a"][0] == B
    assert state["doc_a"][1][0][1] != OLD
    assert state["doc_b"] == (A, [(state["doc_b"][1][0][0], OLD)])

    again = Hooked()
    assert _run(conn, again) == {"re_embedded": 1, "failed": []}
    assert again.texts == ["two"]  # doc_a, already on B, is not embedded again


def test_a_failure_mid_document_rolls_the_whole_document_back(conn):
    _doc(conn, "doc_a", ["one", "two"])
    _doc(conn, "doc_b", ["three"])

    class Short(FakeEmbeddings):
        """Right-sized vectors, except a 4-dimension one for the second chunk."""

        def embed_documents(self, texts):
            vectors = super().embed_documents(texts)
            return [vectors[0], [0.0] * 4] if len(texts) == 2 else vectors

    result = _run(conn, Short())

    assert result == {"re_embedded": 1, "failed": ["doc_a"]}
    state = _state(conn)
    assert [v for _, v in state["doc_a"][1]] == [OLD, OLD]  # not even chunk one
    assert state["doc_a"][0] == A
    assert state["doc_b"][0] == B


def test_an_embedding_failure_is_counted_and_the_run_goes_on(conn):
    _doc(conn, "doc_a", ["one"])
    _doc(conn, "doc_b", ["two"])

    def fail_first(n, texts):
        if n == 1:
            raise ConnectionError("provider down")

    result = _run(conn, Hooked(fail_first))

    assert result == {"re_embedded": 1, "failed": ["doc_a"]}
    assert [m for m, _ in _state(conn).values()] == [A, B]


def _upload(conn):
    return ingest(
        conn, b"fresh", "f.txt", {"good": GoodConnector()}, FakeEmbeddings(), B
    )


def test_an_upload_during_a_run_is_refused_with_the_progress(conn):
    _doc(conn, "doc_a", ["one"])
    conn.execute(
        "INSERT INTO jobs (public_id, kind, state, payload, done, total)"
        " VALUES ('job_r', 're_embed', 'running', '{}', 3, 12)"
    )
    refused = []

    def upload(n, texts):
        try:
            _upload(conn)
        except EmbeddingModelMismatch as exc:
            refused.append(str(exc))

    _run(conn, Hooked(upload))

    assert refused == [
        "Re-embedding is in progress (3 of 12). Upload again when it finishes."
    ]
    assert conn.execute("SELECT count(*) FROM documents").fetchone() == (1,)


def test_the_refusal_before_the_job_has_counted_leaves_out_the_numbers(conn):
    _doc(conn, "doc_a", ["one"])
    conn.execute(
        "INSERT INTO jobs (public_id, kind, state, payload)"
        " VALUES ('job_r', 're_embed', 'queued', '{}')"
    )

    with pytest.raises(EmbeddingModelMismatch) as err:
        _upload(conn)

    assert (
        str(err.value) == "Re-embedding is in progress. Upload again when it finishes."
    )


def test_the_refusal_with_no_job_keeps_the_switch_back_or_delete_message(conn):
    _doc(conn, "doc_a", ["one"])

    with pytest.raises(EmbeddingModelMismatch) as err:
        _upload(conn)

    assert str(err.value).startswith(
        f"Documents are indexed with {A}, but PLUMBLINE_EMBEDDINGS is {B}."
    )


def test_a_document_deleted_before_its_turn_is_never_taken(conn):
    _doc(conn, "doc_a", ["one"])
    _doc(conn, "doc_b", ["two"])

    def delete_b(n, texts):
        conn.execute("DELETE FROM documents WHERE public_id = 'doc_b'")

    embeddings = Hooked(delete_b)
    result = _run(conn, embeddings)

    assert result == {"re_embedded": 1, "failed": []}
    assert embeddings.texts == ["one"]


def test_a_document_deleted_while_it_is_embedded_is_skipped_not_failed(conn):
    _doc(conn, "doc_a", ["one"])

    def delete_a(n, texts):
        conn.execute("DELETE FROM documents WHERE public_id = 'doc_a'")

    result = _run(conn, Hooked(delete_a))

    assert result == {"re_embedded": 0, "failed": []}
    assert conn.execute("SELECT count(*) FROM chunks").fetchone() == (0,)


def test_a_document_with_no_model_recorded_is_taken(conn):
    _doc(conn, "doc_a", ["one"], model=None)

    assert _run(conn, FakeEmbeddings()) == {"re_embedded": 1, "failed": []}
    assert _state(conn)["doc_a"][0] == B


def _collection(conn, public_id, *doc_publics):
    (cid,) = conn.execute(
        "INSERT INTO collections (public_id, name) VALUES (%s, %s) RETURNING id",
        (public_id, public_id),
    ).fetchone()
    for d in doc_publics:
        conn.execute(
            "INSERT INTO document_collections (collection_id, document_id)"
            " SELECT %s, id FROM documents WHERE public_id = %s",
            (cid, d),
        )
    return cid


def test_documents_left_out_are_counted_in_scope(conn):
    _doc(conn, "doc_a", ["x"], model=A)
    _doc(conn, "doc_b", ["x"], model=B)
    _doc(conn, "doc_c", ["x"], model=A)
    only_b = _collection(conn, "col_b", "doc_b")
    mixed = _collection(conn, "col_m", "doc_a", "doc_b")

    def count(scope, model=B):
        return service.count_not_searched(conn, model, scope)

    _doc(conn, "doc_n", ["x"], model=None)  # unknown: searched, so not left out
    assert count(Scope()) == 2
    assert count(Scope((only_b,))) == 0
    assert count(Scope((mixed,))) == 1
    assert count(Scope(())) == 0
    assert count(Scope(), model=None) == 0  # no model configured: nothing is left out


def _record(conn, result):
    return record_answer(
        conn,
        "Q?",
        {"answer": "x", "citations": [], **result},
        chat_model="m",
        embedding_model=B,
        threshold=0.3,
    )


def test_an_abstention_for_left_out_documents_saves_the_answer_not_an_unanswered_row(
    conn,
):
    _record(conn, {"abstained": True, "not_searched": 2})

    assert conn.execute("SELECT count(*) FROM answers").fetchone() == (1,)
    assert conn.execute("SELECT count(*) FROM unanswered_questions").fetchone() == (0,)


def test_a_plain_abstention_is_still_unanswered(conn):
    _record(conn, {"abstained": True})

    assert conn.execute("SELECT count(*) FROM unanswered_questions").fetchone() == (1,)


@pytest.fixture
def api(conn, database_url, job_runner, job_handlers, monkeypatch):
    monkeypatch.setenv("PLUMBLINE_EMBEDDINGS", B)
    job_handlers["re_embed"] = lambda c, payload, progress: service.re_embed(
        c, payload, embeddings=FakeEmbeddings(), model=B, progress=progress
    )

    def request_conn():
        with psycopg.connect(database_url, autocommit=True) as c:
            yield c

    app.dependency_overrides[get_conn] = request_conn
    app.dependency_overrides[get_embeddings] = FakeEmbeddings
    app.dependency_overrides[get_job_runner] = lambda: job_runner
    yield TestClient(app, raise_server_exceptions=False)
    app.dependency_overrides.clear()


def _finished(runner, job_id):
    deadline = time.monotonic() + 5
    while (job := runner.status(job_id))["state"] in ("queued", "running"):
        assert time.monotonic() < deadline
        time.sleep(0.02)
    return job


def test_post_re_embed_is_202_and_the_job_re_embeds_the_documents(
    api, conn, job_runner
):
    _doc(conn, "doc_a", ["one"])

    r = api.post("/documents/re-embed")

    assert r.status_code == 202
    job = _finished(job_runner, r.json()["job_id"])
    assert (job["kind"], job["state"]) == ("re_embed", "succeeded")
    assert job["result"] == {"re_embedded": 1, "failed": []}
    assert _state(conn)["doc_a"][0] == B


def test_post_re_embed_while_running_is_200_with_the_same_job(
    api, conn, job_runner, job_handlers
):
    release = threading.Event()
    job_handlers["re_embed"] = lambda c, payload, progress: (
        release.wait(5) and {"re_embedded": 0, "failed": []}
    )

    first = api.post("/documents/re-embed")
    second = api.post("/documents/re-embed")
    release.set()
    _finished(job_runner, first.json()["job_id"])

    assert first.status_code == 202
    assert (second.status_code, second.json()) == (200, first.json())


def test_post_re_embed_with_another_dimension_is_409_and_creates_no_job(api, conn):
    app.dependency_overrides[get_embeddings] = lambda: FakeEmbeddings(dim=4)
    _doc(conn, "doc_a", ["one"])

    r = api.post("/documents/re-embed")

    assert r.status_code == 409
    assert r.json() == {
        "detail": "The configured embedding model makes 4-dimension vectors, but the"
        " index stores 8. Changing the dimension needs a migration.",
        "code": "embedding_dimension_mismatch",
    }
    assert conn.execute("SELECT count(*) FROM jobs").fetchone() == (0,)
    assert _state(conn)["doc_a"] == (A, [(_state(conn)["doc_a"][1][0][0], OLD)])


def test_a_probe_failure_is_a_503_error_and_submits_nothing(conn):
    class Down:
        def embed_query(self, text):
            raise ConnectionError("provider down")

    runner = FakeJobRunner()

    with pytest.raises(EmbeddingProviderUnavailable):
        service.start_re_embed(conn, runner, Down(), B)

    assert runner.submitted == []


def test_post_re_embed_with_the_provider_down_is_503_with_its_code(api, conn):
    class Down:
        def embed_query(self, text):
            raise ConnectionError("secret-host:11434 refused")

    app.dependency_overrides[get_embeddings] = Down

    r = api.post("/documents/re-embed")

    assert r.status_code == 503
    assert r.json()["code"] == "embedding_provider_unavailable"
    assert "secret-host" not in r.text
    assert conn.execute("SELECT count(*) FROM jobs").fetchone() == (0,)


def test_post_re_embed_with_another_dimension_carries_its_code(api, conn):
    app.dependency_overrides[get_embeddings] = lambda: FakeEmbeddings(dim=4)

    assert (
        api.post("/documents/re-embed").json()["code"] == "embedding_dimension_mismatch"
    )


def _down_at(*calls):
    """Embeddings whose Nth embed call (1-based, over all documents) raises ConnectionError."""

    def on_call(n, texts):
        if n in calls:
            raise ConnectionError("provider down")

    return Hooked(on_call)


def test_three_provider_errors_in_a_row_fail_the_job(conn):
    for n in range(5):
        _doc(conn, f"doc_{n}", [f"t{n}"])

    with pytest.raises(JobFailed, match="^embedding model unreachable$"):
        _run(conn, _down_at(1, 2, 3))

    assert [m for m, _ in _state(conn).values()] == [A] * 5  # nothing half done


def test_a_success_resets_the_provider_error_streak(conn):
    for n in range(6):
        _doc(conn, f"doc_{n}", [f"t{n}"])

    result = _run(conn, _down_at(1, 2, 4, 5))  # two errors, a success, two errors

    assert result["re_embedded"] == 2 and len(result["failed"]) == 4


def test_a_one_off_failure_between_provider_errors_resets_the_streak(conn):
    for n in range(4):
        _doc(conn, f"doc_{n}", [f"t{n}"])

    def on_call(n, texts):
        if n in (1, 2, 4):
            raise ConnectionError("down") if n != 2 else ValueError("odd")

    result = _run(conn, Hooked(on_call))

    assert len(result["failed"]) == 3


def test_a_job_failed_reason_is_the_jobs_error_and_never_exception_text(
    conn, job_runner, job_handlers
):
    for n in range(3):
        _doc(conn, f"doc_{n}", [f"t{n}"])
    job_handlers["re_embed"] = lambda c, payload, progress: service.re_embed(
        c, payload, embeddings=_down_at(1, 2, 3), model=B, progress=progress
    )

    job_id, _ = job_runner.submit("re_embed", {})
    job = _finished(job_runner, job_id)

    assert (job["state"], job["error"], job["result"]) == (
        "failed",
        "embedding model unreachable",
        None,
    )


def test_the_real_handler_re_embeds_a_small_corpus(conn, monkeypatch):
    monkeypatch.setenv("PLUMBLINE_EMBEDDINGS", B)
    monkeypatch.setattr(
        "plumbline.api.deps._embeddings", lambda settings: FakeEmbeddings()
    )
    _doc(conn, "doc_a", ["one", "three"])
    _doc(conn, "doc_b", ["four"], model=B)
    progress = []

    handler = _re_embed_handler(Settings.from_env())
    result = handler(conn, {}, lambda *a: progress.append(a))

    assert result == {"re_embedded": 1, "failed": []}
    assert progress[-1] == (1, 1)
    state = _state(conn)
    assert state["doc_a"][0] == B
    assert state["doc_a"][1][0][1] != OLD
    assert state["doc_b"][1][0][1] == OLD  # already on B: not touched


def test_the_real_handler_fails_the_job_when_no_model_is_configured(conn, monkeypatch):
    monkeypatch.delenv("PLUMBLINE_EMBEDDINGS", raising=False)

    with pytest.raises(JobFailed, match="no embedding model configured"):
        _re_embed_handler(Settings.from_env())(conn, {}, lambda *a: None)


class _Broken:
    def embed_query(self, text):
        raise ValueError("bad response from the model")


def test_a_probe_error_that_is_not_a_connection_failure_is_not_a_503(conn):
    runner = FakeJobRunner()

    with pytest.raises(ValueError):
        service.start_re_embed(conn, runner, _Broken(), B)

    assert runner.submitted == []


def test_post_re_embed_with_a_non_connection_probe_error_is_a_500(api, conn):
    app.dependency_overrides[get_embeddings] = _Broken

    r = api.post("/documents/re-embed")

    assert r.status_code == 500
    assert "bad response" not in r.text
    assert conn.execute("SELECT count(*) FROM jobs").fetchone() == (0,)


def test_post_re_embed_with_no_model_configured_is_a_503_with_its_code(
    api, conn, monkeypatch
):
    monkeypatch.delenv("PLUMBLINE_EMBEDDINGS")

    r = api.post("/documents/re-embed")

    assert r.status_code == 503
    assert r.json() == {
        "detail": "No embedding model is configured. Set PLUMBLINE_EMBEDDINGS.",
        "code": "embedding_provider_unavailable",
    }
    assert conn.execute("SELECT count(*) FROM jobs").fetchone() == (0,)
