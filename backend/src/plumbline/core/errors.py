"""Base classes for request errors; routes map them to status codes."""

import re

from plumbline.core.vocab import ErrorCode

# Something a user must not see: a traceback, site-packages, a Windows (C:\ or UNC)
# path, or a POSIX path (a "/" that starts a word, so "a/b" and URLs pass).
INTERNALS = re.compile(r"Traceback|site-packages|[A-Za-z]:\\|\\\\|(?:^|[\s'\"(=])/\w")
PARSE_FALLBACK = "file could not be parsed"


def safe_parse_message(exc: Exception) -> str:
    """The exception's text, unless it looks like internals (path, traceback)."""
    text = str(exc)
    return PARSE_FALLBACK if INTERNALS.search(text) else text


class PlumblineError(Exception):
    # A stable machine-readable code for clients to branch on; None sends no `code`.
    code: ErrorCode | None = None


class NotFound(PlumblineError): ...


class Conflict(PlumblineError): ...


class InvalidInput(PlumblineError): ...


class Unsupported(PlumblineError): ...


class Unavailable(PlumblineError): ...


class EmbeddingModelMismatch(Conflict):
    """A stored document was embedded with a model other than the configured one."""

    code = "embedding_model_mismatch"


class EmbeddingDimensionMismatch(Conflict):
    """The configured model's vectors are a different length than the index stores."""

    code = "embedding_dimension_mismatch"


class EmbeddingProviderUnavailable(Unavailable):
    """The embedding model could not be reached or is not configured."""

    code = "embedding_provider_unavailable"


class JobFailed(Exception):
    """Raised by a job handler to end the job `failed` with this fixed, user-safe
    reason as its `error`, instead of the generic `job failed`. Never put exception
    text, paths or ids in it."""
