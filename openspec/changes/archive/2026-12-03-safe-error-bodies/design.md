## Context

`api/errors.py` maps every error, `ParseError` included, to `{"detail": str(exc)}`. `pdf.py:35` and `docx.py:41` raise `ParseError(f"unreadable …: {exc}") from exc`. `features/documents/service.py` puts `str(exc)` into `failed[].reason` (200 body) and raises `NotFound(f"samples directory not found: {directory}")`. `tests/test_error_map.py` has `_no_internals` (rejects `Traceback`, `\`, `/tmp`, `site-packages`).

## Decisions

### Fix at the source (triage decision 1)

- `ParseError("unreadable PDF") from exc`, `ParseError("unreadable DOCX") from exc`. "no extractable text (scanned PDFs are not supported)" and "no text found in document" stay.

### Safety net in `core/errors.py` (triage decision 1)

```python
INTERNALS = re.compile(r"Traceback|site-packages|[A-Za-z]:\\|\\\\|(?:^|[\s'\"(=])/\w")
PARSE_FALLBACK = "file could not be parsed"

def safe_parse_message(exc: Exception) -> str:
    """The exception's text, unless it looks like internals (path, traceback)."""
    text = str(exc)
    return PARSE_FALLBACK if INTERNALS.search(text) else text
```

- `core` stays free of I/O (`re` only). The exact regex is settled in task 1.1 against the cases in decision 6; the shape above is the intent.
- **False positives**: none of today's fixed messages contains a `/` after whitespace, a backslash or a drive letter ("unsupported file type '.png'; supported: .docx, .pdf", "no extractable text (scanned PDFs are not supported)", "no text found in document", "unreadable PDF", "unreadable DOCX"). A test lists them and asserts each passes through unchanged, so a future fixed message that starts a word with `/` fails loudly.

### Where it is applied (triage decisions 1, 3)

- `api/errors.py`: `ParseError` gets its own handler: `log.warning("parse error: %s", exc, exc_info=exc)`, then `{"detail": safe_parse_message(exc)}` with 422. The other mapped errors keep the generic handler (fixed text, not logged).
- Samples loop: `reason = safe_parse_message(exc)` for `UnsupportedFileType` and `ParseError`; `log.warning("sample %s failed: %s", path.name, exc, exc_info=exc)`.

### Samples 404 (triage decision 4)

- `log.warning("samples directory not found: %s", directory)`; `raise NotFound("samples directory not found")`.

### Shared pattern in tests (triage decision 6)

- `_no_internals(body)` asserts `not INTERNALS.search(body)` (imported from `core.errors`), replacing its own list. It is applied to: the corrupt PDF and corrupt DOCX 422s, the samples 404, and every `failed[].reason`.

### Tests that change on purpose (triage decision 5)

- `test_error_map.py::test_parse_error_422`: `{"detail": "unreadable PDF: Stream has ended unexpectedly"}` → `{"detail": "unreadable PDF"}`, plus `caplog` shows the library cause.
- `test_documents_api.py::test_samples_dir_missing_404` and `test_documents_service.py` (line 125): the fixed text, plus `caplog` shows the path.
- Each recorded in `verification.md` with old and new body.

### New tests (triage decisions 5, 6)

- Safety net: a fake connector raising `ParseError("failed at C:\\Users\\x\\a.pdf")` on upload gives `422 {"detail": "file could not be parsed"}`, and the original text is in the log; the same through the samples loop gives that `reason`.
- `safe_parse_message` unit cases: a Windows path, a POSIX path (`/home/x/a.pdf`), `Traceback (most recent call last)`, `site-packages` → fallback; every current fixed message → unchanged.

### Connector guide (triage decision 2)

- "A `ParseError` message is shown to users: use fixed text and keep the library error as `__cause__` (`raise ParseError("not UTF-8 text") from exc`). The API replaces a message that contains a path or traceback with a fixed fallback and logs the original; that net catches obvious leaks, it does not make any message safe. Third-party connector messages are the operator's responsibility."

## Interfaces

```python
# core/errors.py
INTERNALS: re.Pattern[str]
PARSE_FALLBACK: str = "file could not be parsed"
def safe_parse_message(exc: Exception) -> str: ...
```

## Data

none

## Risks / Open Questions

- The pattern is a heuristic: it catches paths and tracebacks, not every possible internal detail. The guide says so.
