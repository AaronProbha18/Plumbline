"""Service rules with fake `repo`, `ingest` and collections service: no Postgres."""

import logging
from dataclasses import replace
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest
from fake_connectors import LEAK
from fake_jobs import FakeJobRunner

from plumbline.connectors import ParseError
from plumbline.core.errors import INTERNALS, NotFound
from plumbline.features.documents import service
from plumbline.features.documents.repo import DocumentRow
from plumbline.ingest.pipeline import IngestResult, UnsupportedFileType

WHEN = datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC)
RESULT = IngestResult("doc_1", "T", "pdf", 2, created=True)


class FakeCollections:
    def __init__(self, known=(), member_of=None):
        self.known = known
        self.member_of = member_of or {}
        self.calls = []

    def exists(self, conn, public_id):
        self.calls.append(("exists", public_id))
        return public_id in self.known

    def add_document(self, conn, public_id, document_id):
        self.calls.append(("add_document", public_id, document_id))

    def of_documents(self, conn):
        return self.member_of


@pytest.fixture
def collections(monkeypatch):
    fake = FakeCollections(known=("col_1",))
    monkeypatch.setattr(service, "collections_service", fake)
    return fake


@pytest.fixture
def ingested(monkeypatch):
    """Replace `ingest`; `calls` records the filenames, `fail` maps a name to an error."""
    state = SimpleNamespace(calls=[], models=[], fail={}, created=True)

    def fake(conn, data, filename, connectors, embeddings, embedding_model):
        state.calls.append(filename)
        state.models.append(embedding_model)
        if filename in state.fail:
            raise state.fail[filename]
        return replace(RESULT, created=state.created)

    monkeypatch.setattr(service, "ingest", fake)
    return state


def test_unknown_collection_is_not_found_and_nothing_is_ingested(collections, ingested):
    with pytest.raises(NotFound) as exc:
        service.upload(None, b"x", "a.pdf", {}, None, "m", FakeJobRunner(), "col_nope")

    assert str(exc.value) == "Collection not found"
    assert ingested.calls == []


def test_known_collection_gets_the_document_after_ingest(collections, ingested):
    out = service.upload(None, b"x", "a.pdf", {}, None, "m", FakeJobRunner(), "col_1")

    assert out["document_id"] == "doc_1" and out["created"] is True
    assert ingested.calls == ["a.pdf"]
    assert collections.calls == [
        ("exists", "col_1"),
        ("add_document", "col_1", "doc_1"),
    ]


def test_upload_and_samples_pass_the_configured_model_to_ingest(
    collections, ingested, tmp_path
):
    (tmp_path / "s.pdf").write_bytes(b"x")

    service.upload(None, b"x", "a.pdf", {}, None, "model-a", FakeJobRunner())
    service.index_samples(None, tmp_path, {}, None, "model-a", FakeJobRunner())

    assert ingested.models == ["model-a", "model-a"]


def test_upload_without_collection_skips_the_collections_service(collections, ingested):
    service.upload(None, b"x", "a.pdf", {}, None, "m", FakeJobRunner())

    assert collections.calls == []


def test_a_created_upload_submits_the_job_once_after_ingest(collections, ingested):
    runner = FakeJobRunner()

    service.upload(None, b"x", "a.pdf", {}, None, "m", runner, "col_1")

    assert runner.submitted == [("starter_questions", {})]


def test_a_duplicate_upload_submits_nothing(collections, ingested):
    ingested.created = False
    runner = FakeJobRunner()

    out = service.upload(None, b"x", "a.pdf", {}, None, "m", runner)

    assert out["created"] is False and runner.submitted == []


def test_an_unknown_collection_submits_nothing(collections, ingested):
    runner = FakeJobRunner()

    with pytest.raises(NotFound):
        service.upload(None, b"x", "a.pdf", {}, None, "m", runner, "col_nope")

    assert runner.submitted == []


def test_a_failed_ingest_submits_nothing(collections, ingested):
    ingested.fail = {"a.pdf": ParseError("bad pdf")}
    runner = FakeJobRunner()

    with pytest.raises(ParseError):
        service.upload(None, b"x", "a.pdf", {}, None, "m", runner)

    assert runner.submitted == []


def test_a_submit_failure_does_not_fail_the_upload_and_is_logged(
    collections, ingested, caplog
):
    runner = FakeJobRunner(fail=RuntimeError("pool exhausted"))

    with caplog.at_level(logging.ERROR):
        out = service.upload(None, b"x", "a.pdf", {}, None, "m", runner)

    assert out["document_id"] == "doc_1"
    assert "starter questions job could not be submitted" in caplog.text


def test_samples_submit_the_job_once_after_all_files(ingested, tmp_path):
    for name in ("a.pdf", "b.pdf"):
        (tmp_path / name).write_bytes(b"x")
    runner = FakeJobRunner()

    service.index_samples(None, tmp_path, {}, None, "m", runner)

    assert ingested.calls == ["a.pdf", "b.pdf"]
    assert runner.submitted == [("starter_questions", {})]


def test_samples_that_were_all_indexed_before_submit_nothing(ingested, tmp_path):
    (tmp_path / "a.pdf").write_bytes(b"x")
    ingested.created = False
    runner = FakeJobRunner()

    service.index_samples(None, tmp_path, {}, None, "m", runner)

    assert runner.submitted == []


def test_samples_that_all_failed_submit_nothing(ingested, tmp_path):
    (tmp_path / "a.pdf").write_bytes(b"x")
    ingested.fail = {"a.pdf": ParseError("bad pdf")}
    runner = FakeJobRunner()

    service.index_samples(None, tmp_path, {}, None, "m", runner)

    assert runner.submitted == []


def test_samples_run_in_sorted_order(ingested, tmp_path):
    for name in ("b.pdf", "a.pdf", "c.pdf"):
        (tmp_path / name).write_bytes(b"x")
    (tmp_path / "dir").mkdir()

    out = service.index_samples(None, tmp_path, {}, None, "m", FakeJobRunner())

    assert ingested.calls == ["a.pdf", "b.pdf", "c.pdf"]
    assert [i["filename"] for i in out["indexed"]] == ["a.pdf", "b.pdf", "c.pdf"]
    assert out["failed"] == []


def test_samples_collect_unsupported_and_parse_errors(ingested, tmp_path):
    for name in ("a.pdf", "b.txt", "c.pdf"):
        (tmp_path / name).write_bytes(b"x")
    ingested.fail = {
        "b.txt": UnsupportedFileType("unsupported file type '.txt'"),
        "c.pdf": ParseError("bad pdf"),
    }

    out = service.index_samples(None, tmp_path, {}, None, "m", FakeJobRunner())

    assert [i["filename"] for i in out["indexed"]] == ["a.pdf"]
    assert out["failed"] == [
        {"filename": "b.txt", "reason": "unsupported file type '.txt'"},
        {"filename": "c.pdf", "reason": "bad pdf"},
    ]
    assert not any(INTERNALS.search(f["reason"]) for f in out["failed"])


def test_samples_replace_a_path_in_the_reason_and_log_it(ingested, tmp_path, caplog):
    (tmp_path / "a.pdf").write_bytes(b"x")
    ingested.fail = {"a.pdf": ParseError(LEAK)}

    with caplog.at_level(logging.WARNING):
        out = service.index_samples(None, tmp_path, {}, None, "m", FakeJobRunner())

    assert out["failed"] == [
        {"filename": "a.pdf", "reason": "file could not be parsed"}
    ]
    assert LEAK in caplog.text


def test_samples_let_other_errors_propagate(ingested, tmp_path):
    (tmp_path / "a.pdf").write_bytes(b"x")
    ingested.fail = {"a.pdf": RuntimeError("boom")}

    with pytest.raises(RuntimeError, match="boom"):
        service.index_samples(None, tmp_path, {}, None, "m", FakeJobRunner())


def test_missing_samples_directory_is_not_found(ingested, tmp_path, caplog):
    missing = tmp_path / "nope"

    with caplog.at_level(logging.WARNING), pytest.raises(NotFound) as exc:
        service.index_samples(None, missing, {}, None, "m", FakeJobRunner())

    assert str(exc.value) == "samples directory not found"
    assert str(missing) in caplog.text
    assert ingested.calls == []


def test_list_merges_collections_and_defaults_to_empty(monkeypatch):
    rows = [
        DocumentRow("doc_1", "One", "pdf", WHEN),
        DocumentRow("doc_2", "Two", "docx", WHEN),
    ]
    monkeypatch.setattr(service, "repo", SimpleNamespace(list_documents=lambda c: rows))
    member = [{"id": "col_1", "name": "HR"}]
    monkeypatch.setattr(
        service, "collections_service", FakeCollections(member_of={"doc_1": member})
    )

    assert service.list_documents(None) == [
        {
            "document_id": "doc_1",
            "title": "One",
            "connector": "pdf",
            "created_at": WHEN,
            "collections": member,
        },
        {
            "document_id": "doc_2",
            "title": "Two",
            "connector": "docx",
            "created_at": WHEN,
            "collections": [],
        },
    ]


class TxConn:
    """Logs transaction entry and exit into the shared `events` list."""

    def __init__(self, events):
        self.events = events

    def transaction(self):
        return self

    def __enter__(self):
        self.events.append("begin")

    def __exit__(self, *exc):
        self.events.append("end")


def _delete_repo(events, deleted):
    def clear(c, i):
        events.append(("clear", i))

    def delete(c, i):
        events.append(("delete", i))
        return deleted

    return SimpleNamespace(clear_saved_passages=clear, delete_document=delete)


def test_delete_not_found_when_nothing_was_deleted(monkeypatch):
    events = []
    monkeypatch.setattr(service, "repo", _delete_repo(events, False))

    with pytest.raises(NotFound) as exc:
        service.delete(TxConn(events), "doc_nope")

    assert str(exc.value) == "Document not found"
    assert events[-1] == "end"  # the exception leaves the transaction, so it rolls back


def test_delete_clears_passages_then_deletes_in_one_transaction(monkeypatch):
    events = []
    monkeypatch.setattr(service, "repo", _delete_repo(events, True))

    assert service.delete(TxConn(events), "doc_1") is None
    assert events == ["begin", ("clear", "doc_1"), ("delete", "doc_1"), "end"]
