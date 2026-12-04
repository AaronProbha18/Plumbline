"""Service rules with fake `repo`, `ingest` and collections service: no Postgres."""

import logging
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest
from fake_connectors import LEAK

from plumbline.connectors import ParseError
from plumbline.core.errors import INTERNALS, NotFound
from plumbline.features.documents import service
from plumbline.features.documents.repo import DocumentRow
from plumbline.ingestion import IngestResult, UnsupportedFileType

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
    state = SimpleNamespace(calls=[], fail={})

    def fake(conn, data, filename, connectors, embeddings):
        state.calls.append(filename)
        if filename in state.fail:
            raise state.fail[filename]
        return RESULT

    monkeypatch.setattr(service, "ingest", fake)
    return state


def test_unknown_collection_is_not_found_and_nothing_is_ingested(collections, ingested):
    with pytest.raises(NotFound) as exc:
        service.upload(None, b"x", "a.pdf", {}, None, "col_nope")

    assert str(exc.value) == "Collection not found"
    assert ingested.calls == []


def test_known_collection_gets_the_document_after_ingest(collections, ingested):
    out = service.upload(None, b"x", "a.pdf", {}, None, "col_1")

    assert out["document_id"] == "doc_1" and out["created"] is True
    assert ingested.calls == ["a.pdf"]
    assert collections.calls == [
        ("exists", "col_1"),
        ("add_document", "col_1", "doc_1"),
    ]


def test_upload_without_collection_skips_the_collections_service(collections, ingested):
    service.upload(None, b"x", "a.pdf", {}, None)

    assert collections.calls == []


def test_samples_run_in_sorted_order(ingested, tmp_path):
    for name in ("b.pdf", "a.pdf", "c.pdf"):
        (tmp_path / name).write_bytes(b"x")
    (tmp_path / "dir").mkdir()

    out = service.index_samples(None, tmp_path, {}, None)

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

    out = service.index_samples(None, tmp_path, {}, None)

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
        out = service.index_samples(None, tmp_path, {}, None)

    assert out["failed"] == [
        {"filename": "a.pdf", "reason": "file could not be parsed"}
    ]
    assert LEAK in caplog.text


def test_samples_let_other_errors_propagate(ingested, tmp_path):
    (tmp_path / "a.pdf").write_bytes(b"x")
    ingested.fail = {"a.pdf": RuntimeError("boom")}

    with pytest.raises(RuntimeError, match="boom"):
        service.index_samples(None, tmp_path, {}, None)


def test_missing_samples_directory_is_not_found(ingested, tmp_path, caplog):
    missing = tmp_path / "nope"

    with caplog.at_level(logging.WARNING), pytest.raises(NotFound) as exc:
        service.index_samples(None, missing, {}, None)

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


def test_delete_not_found_when_nothing_was_deleted(monkeypatch):
    monkeypatch.setattr(
        service, "repo", SimpleNamespace(delete_document=lambda c, i: False)
    )

    with pytest.raises(NotFound) as exc:
        service.delete(None, "doc_nope")

    assert str(exc.value) == "Document not found"


def test_delete_returns_none_when_a_row_went(monkeypatch):
    monkeypatch.setattr(
        service, "repo", SimpleNamespace(delete_document=lambda c, i: True)
    )

    assert service.delete(None, "doc_1") is None
