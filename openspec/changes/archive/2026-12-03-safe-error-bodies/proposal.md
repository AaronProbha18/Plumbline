Issue: #119

## Why

Some error bodies reveal internals. The built-in connectors put the parser library's text into `ParseError` (`"unreadable PDF: Stream has ended unexpectedly"`), which reaches the user as the 422 upload body and, unnoticed until triage, as `failed[].reason` in the **200** body of `POST /documents/samples`. The samples 404 echoes the absolute server path. The connector guide teaches the same pattern (`ParseError(f"not UTF-8 text: {exc}")`).

## What Changes

- **At the source**: `pdf.py` and `docx.py` raise `ParseError("unreadable PDF") from exc` / `ParseError("unreadable DOCX") from exc`. Their two existing fixed messages stay, including "no extractable text (scanned PDFs are not supported)".
- **Safety net**: `core/errors.py` gains one compiled pattern (`INTERNALS`: an absolute path, a traceback marker, `site-packages`) and `safe_parse_message(exc) -> str`, returning `str(exc)` unless it matches, else `"file could not be parsed"`. Used by the `ParseError` handler in `api/errors.py` and by the samples loop for `failed[].reason`. A plugin connector with a helpful fixed message keeps it; one that leaks a path or traceback gets the fallback.
- **Logging**: the `ParseError` handler logs at warning with `exc_info` (the library cause included); the samples loop logs each failed file the same way.
- **Samples 404**: body `"samples directory not found"`; the service logs the path at warning.
- **Tests**: `_no_internals` uses the same `INTERNALS` pattern, so the guard and the tests cannot drift. Three body assertions change on purpose (recorded in `verification.md`).
- **Connector guide**: a `ParseError` message is shown to users and must be fixed text, with the library error kept as `__cause__`; the example drops `{exc}`; the safety net is named, and third-party messages remain the operator's responsibility.

## Non-Goals

- Changing parsing, extraction or which files fail; FastAPI's own request-validation 422s (they echo the caller's own input); the frontend; a conformance-kit check on messages.

## Capabilities

### New

- none

### Modified

- `document-ingestion`: "Reject unsupported or unreadable files" (fixed parse message; path/traceback replaced; parser error logged)
- `sample-documents`: "Index samples on request" (fixed 404 text with the path logged; safe failure reason)

## Risk

| Area | Yes/No | Note |
| --- | --- | --- |
| Answer quality (retrieval, ranking, chunking, embeddings, prompts, graph) | No | Parsing and extraction unchanged; only error text. |
| Connector / ingestion | Yes | Built-in connectors' `ParseError` text changes; which files fail does not. |
| Auth / document ACLs | No | |
| Public API or stream contract | Yes | 422 upload body, samples 404 body and `failed[].reason` text change. Status codes and shapes unchanged; the frontend shows `detail` as-is. |
| Persistence / migration | No | |
| New external dependency or service | No | |

## Impact

`backend/src/plumbline/core/errors.py`, `api/errors.py`, `connectors/builtin/{pdf,docx}.py`, `features/documents/service.py`; backend tests (`test_error_map.py`, `test_documents_api.py`, `test_documents_service.py`, new safety-net tests); `docs/guides/connector-development-guide.md`.
