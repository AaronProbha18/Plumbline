import re
import time
from pathlib import Path
from unittest.mock import patch

import psycopg
import pytest
from fake_embeddings import FailingEmbeddings, FakeEmbeddings

from plumbline.connectors import ParseError
from plumbline.connectors.builtin.docx import DocxConnector
from plumbline.connectors.builtin.pdf import PdfConnector
from plumbline.core.errors import EmbeddingModelMismatch
from plumbline.ingest import pipeline
from plumbline.ingest.pipeline import (
    UnsupportedFileType,
    indexed_models,
    ingest,
    is_mismatch,
    new_document_id,
)

EVALS = Path(__file__).parents[2] / "evals" / "connectors"
PDF = (EVALS / "pdf" / "corpus" / "returns-policy.pdf").read_bytes()
DOCX = (EVALS / "docx" / "corpus" / "employee-handbook.docx").read_bytes()
CONNECTORS = {"pdf": PdfConnector(), "docx": DocxConnector()}
MODEL = "ollama:model-a"
DOC_ID = re.compile(r"^doc_[0-9A-HJKMNP-TV-Z]{26}$")


@pytest.fixture
def conn(migrate, database_url):
    migrate()
    with psycopg.connect(database_url, autocommit=True) as c:
        yield c


def _counts(conn):
    return conn.execute(
        "SELECT (SELECT count(*) FROM documents), (SELECT count(*) FROM chunks)"
    ).fetchone()


@pytest.mark.db
def test_pdf_is_indexed(conn):
    result = ingest(conn, PDF, "returns.pdf", CONNECTORS, FakeEmbeddings(), MODEL)

    assert result.created and result.connector == "pdf" and result.chunks > 0
    assert DOC_ID.match(result.document_id)
    locators = [r[0] for r in conn.execute("SELECT locator FROM chunks")]
    assert locators and all(re.fullmatch(r"p\. \d+", loc) for loc in locators)


@pytest.mark.db
def test_docx_is_indexed(conn):
    result = ingest(conn, DOCX, "handbook.docx", CONNECTORS, FakeEmbeddings(), MODEL)

    assert result.created and result.connector == "docx" and result.chunks > 0


@pytest.mark.db
def test_same_bytes_twice_is_idempotent(conn):
    first = ingest(conn, PDF, "a.pdf", CONNECTORS, FakeEmbeddings(), MODEL)
    embeddings = FakeEmbeddings()

    second = ingest(conn, PDF, "renamed.pdf", CONNECTORS, embeddings, MODEL)

    assert second.document_id == first.document_id and not second.created
    assert second.chunks == first.chunks
    assert _counts(conn) == (1, first.chunks)
    assert embeddings.calls == 0


def _miss_once():
    """`_existing` misses on its next call only; later calls are real."""
    real, calls = pipeline._existing, []

    def fake(conn, content_hash):
        calls.append(content_hash)
        return None if len(calls) == 1 else real(conn, content_hash)

    return patch.object(pipeline, "_existing", fake)


@pytest.mark.db
def test_lost_race_returns_the_first_document(conn):
    first = ingest(conn, PDF, "a.pdf", CONNECTORS, FakeEmbeddings(), MODEL)

    with _miss_once():  # the existence check misses, so the insert hits the constraint
        second = ingest(conn, PDF, "b.pdf", CONNECTORS, FakeEmbeddings(), MODEL)

    assert second.document_id == first.document_id and not second.created
    assert second.chunks == first.chunks
    # only this content's rows: no second document, no second set of chunks
    assert conn.execute(
        "SELECT count(DISTINCT d.id), count(c.id) FROM documents d"
        " LEFT JOIN chunks c ON c.document_id = d.id WHERE d.public_id = %s",
        (first.document_id,),
    ).fetchone() == (1, first.chunks)
    assert conn.execute(
        "SELECT count(*) FROM documents WHERE filename = 'b.pdf'"
    ).fetchone() == (0,)


@pytest.mark.db
def test_unique_violation_without_an_existing_document_is_raised(conn):
    ingest(conn, PDF, "a.pdf", CONNECTORS, FakeEmbeddings(), MODEL)

    with (
        patch.object(pipeline, "_existing", lambda *_: None),
        pytest.raises(psycopg.errors.UniqueViolation),
    ):
        ingest(conn, PDF, "b.pdf", CONNECTORS, FakeEmbeddings(), MODEL)


@pytest.mark.db
def test_embedding_failure_stores_nothing(conn):
    with pytest.raises(ConnectionError):
        ingest(conn, PDF, "a.pdf", CONNECTORS, FailingEmbeddings(), MODEL)

    assert _counts(conn) == (0, 0)


@pytest.mark.db
def test_insert_failure_rolls_back(conn):
    with pytest.raises(psycopg.errors.DataException, match="dimensions"):
        ingest(conn, PDF, "a.pdf", CONNECTORS, FakeEmbeddings(dim=4), MODEL)

    assert _counts(conn) == (0, 0)


@pytest.mark.db
def test_unsupported_type(conn):
    with pytest.raises(UnsupportedFileType, match=r"\.docx, \.pdf"):
        ingest(conn, b"\x89PNG", "photo.png", CONNECTORS, FakeEmbeddings(), MODEL)

    assert _counts(conn) == (0, 0)


@pytest.mark.db
def test_corrupt_pdf_stores_nothing(conn):
    with pytest.raises(ParseError):
        ingest(conn, b"not a pdf", "bad.pdf", CONNECTORS, FakeEmbeddings(), MODEL)

    assert _counts(conn) == (0, 0)


def test_new_document_id_format_and_order():
    a = new_document_id()
    time.sleep(0.002)
    b = new_document_id()

    assert DOC_ID.match(a) and DOC_ID.match(b)
    assert a < b


def _recorded(conn):
    return conn.execute("SELECT filename, embedding_model FROM documents").fetchall()


def _insert_doc(conn, name, model):
    conn.execute(
        "INSERT INTO documents (public_id, content_hash, title, filename, connector,"
        " embedding_model) VALUES (%s, repeat(%s, 64), 't', %s, 'pdf', %s)",
        (f"doc_{name}", name, f"{name}.pdf", model),
    )


@pytest.mark.db
def test_the_configured_model_is_recorded(conn):
    ingest(conn, PDF, "a.pdf", CONNECTORS, FakeEmbeddings(), MODEL)

    assert _recorded(conn) == [("a.pdf", MODEL)]


@pytest.mark.db
def test_a_mismatch_refuses_before_parse_embed_and_write(conn):
    first = ingest(conn, PDF, "a.pdf", CONNECTORS, FakeEmbeddings(), MODEL)
    embeddings = FakeEmbeddings()

    # Corrupt bytes: a parse would raise ParseError, so the mismatch must come first.
    with pytest.raises(EmbeddingModelMismatch) as exc:
        ingest(conn, b"not a pdf", "b.pdf", CONNECTORS, embeddings, "ollama:model-b")

    detail = str(exc.value)
    assert MODEL in detail and "ollama:model-b" in detail
    assert "PLUMBLINE_EMBEDDINGS" in detail and "delete the documents" in detail
    assert embeddings.calls == 0
    assert _counts(conn) == (1, first.chunks)


@pytest.mark.db
def test_a_mixed_library_is_refused_and_names_every_indexed_model(conn):
    _insert_doc(conn, "a", "model-a")
    _insert_doc(conn, "b", "model-b")

    with pytest.raises(EmbeddingModelMismatch, match="model-a, model-b"):
        ingest(conn, PDF, "c.pdf", CONNECTORS, FakeEmbeddings(), "model-a")

    assert _counts(conn)[0] == 2


@pytest.mark.db
def test_an_empty_library_is_accepted(conn):
    assert ingest(conn, PDF, "a.pdf", CONNECTORS, FakeEmbeddings(), MODEL).created


@pytest.mark.db
def test_unrecorded_documents_do_not_count(conn):
    _insert_doc(conn, "a", None)

    assert ingest(conn, PDF, "b.pdf", CONNECTORS, FakeEmbeddings(), MODEL).created


@pytest.mark.db
def test_ids_are_compared_as_exact_strings(conn):
    _insert_doc(conn, "a", "ollama:nomic-embed-text")

    with pytest.raises(EmbeddingModelMismatch):
        ingest(
            conn,
            PDF,
            "b.pdf",
            CONNECTORS,
            FakeEmbeddings(),
            "ollama:nomic-embed-text:latest",
        )


@pytest.mark.db
def test_the_same_bytes_under_a_mismatch_return_the_existing_document(conn):
    first = ingest(conn, PDF, "a.pdf", CONNECTORS, FakeEmbeddings(), MODEL)

    second = ingest(conn, PDF, "a.pdf", CONNECTORS, FakeEmbeddings(), "ollama:model-b")

    assert second.document_id == first.document_id and not second.created


@pytest.mark.db
def test_an_unsupported_type_is_still_415_under_a_mismatch(conn):
    _insert_doc(conn, "a", "model-a")

    with pytest.raises(UnsupportedFileType):
        ingest(conn, b"\x89PNG", "p.png", CONNECTORS, FakeEmbeddings(), "model-b")


@pytest.mark.db
def test_no_configured_model_skips_the_check_and_records_unknown(conn):
    _insert_doc(conn, "a", "model-a")

    ingest(conn, PDF, "b.pdf", CONNECTORS, FakeEmbeddings(), None)

    assert dict(_recorded(conn)) == {"a.pdf": "model-a", "b.pdf": None}


@pytest.mark.db
def test_indexed_models_are_distinct_sorted_and_leave_unknown_out(conn):
    for name, model in [("a", "m2"), ("b", "m1"), ("c", "m2"), ("d", None)]:
        _insert_doc(conn, name, model)

    assert indexed_models(conn) == ["m1", "m2"]


@pytest.mark.parametrize(
    ("indexed", "configured", "expected"),
    [
        ([], "a", False),
        (["a"], "a", False),
        (["b"], "a", True),
        (["a", "b"], "a", True),
        (["nomic-embed-text"], "nomic-embed-text:latest", True),
    ],
)
def test_is_mismatch(indexed, configured, expected):
    assert is_mismatch(indexed, configured) is expected
