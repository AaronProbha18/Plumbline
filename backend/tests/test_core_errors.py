import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from plumbline.api.errors import ERROR_STATUS, register
from plumbline.connectors import ParseError
from plumbline.core.errors import (
    INTERNALS,
    PARSE_FALLBACK,
    Conflict,
    EmbeddingDimensionMismatch,
    EmbeddingModelMismatch,
    EmbeddingProviderUnavailable,
    InvalidInput,
    PlumblineError,
    Unavailable,
    Unsupported,
    safe_parse_message,
)
from plumbline.features.collections.service import DuplicateName, InvalidName
from plumbline.features.conversations.service import InvalidTitle
from plumbline.features.unanswered.service import ReasonRequired
from plumbline.ingest.pipeline import UnsupportedFileType


@pytest.mark.parametrize(
    ("error", "base"),
    [
        (InvalidTitle, InvalidInput),
        (InvalidName, InvalidInput),
        (ReasonRequired, InvalidInput),
        (DuplicateName, Conflict),
        (UnsupportedFileType, Unsupported),
        (EmbeddingModelMismatch, Conflict),
        (Unavailable, PlumblineError),
    ],
)
def test_request_errors_subclass_their_base(error, base):
    assert issubclass(error, base)
    assert issubclass(base, PlumblineError)


@pytest.mark.parametrize("error", [InvalidTitle, InvalidName, DuplicateName])
def test_value_error_still_matches(error):
    assert issubclass(error, ValueError)


@pytest.mark.parametrize(
    "text",
    [
        r"failed at C:\Users\x\a.pdf",
        r"share \\srv\x\a.pdf",
        "open '/home/x/a.pdf'",
        "/home/x/a.pdf",
        "Traceback (most recent call last)",
        "lib/python3/site-packages/pypdf",
    ],
)
def test_safe_parse_message_replaces_internals(text):
    assert safe_parse_message(ParseError(text)) == PARSE_FALLBACK
    assert INTERNALS.search(text)


@pytest.mark.parametrize(
    "text",
    [
        "unsupported file type '.png'; supported: .docx, .pdf",
        "no extractable text (scanned PDFs are not supported)",
        "no text found in document",
        "unreadable PDF",
        "unreadable DOCX",
        "file could not be parsed",
        "a/b and https://example.com/x",
    ],
)
def test_safe_parse_message_keeps_fixed_text(text):
    assert safe_parse_message(ParseError(text)) == text


def _raising_app(error: Exception) -> TestClient:
    app = FastAPI()
    register(app)

    @app.get("/boom")
    def boom():
        raise error

    return TestClient(app)


def test_embedding_model_mismatch_409_carries_its_code():
    r = _raising_app(EmbeddingModelMismatch("indexed with a")).get("/boom")

    assert r.status_code == 409
    assert r.json() == {"detail": "indexed with a", "code": "embedding_model_mismatch"}


@pytest.mark.parametrize(
    ("error", "status", "code"),
    [
        (EmbeddingDimensionMismatch, 409, "embedding_dimension_mismatch"),
        (EmbeddingProviderUnavailable, 503, "embedding_provider_unavailable"),
    ],
)
def test_embedding_errors_carry_their_codes(error, status, code):
    r = _raising_app(error("x")).get("/boom")

    assert r.status_code == status
    assert r.json() == {"detail": "x", "code": code}


@pytest.mark.parametrize("error", ERROR_STATUS)
def test_errors_without_a_code_send_only_detail(error):
    r = _raising_app(error("x")).get("/boom")

    assert r.status_code == ERROR_STATUS[error]
    assert r.json() == {"detail": "x"}
    assert error.code is None
