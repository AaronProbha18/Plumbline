## Checks Run

Run in this session, from `backend/` unless noted. Postgres (`docker compose` db) was up for the final run.

| Command | Result |
| --- | --- |
| `uv run ruff check .` | All checks passed |
| `uv run ruff format --check .` | 126 files already formatted |
| `uv run python -m pytest -q -rs` | 491 passed, 1 skipped (`test_models.py:67`, needs Ollama + `PLUMBLINE_LLM/EMBEDDINGS=ollama:*`); DB tests ran |
| `mkdocs build --strict` (repo root) | Built, no warnings |
| `openspec validate safe-error-bodies` | Change is valid |
| Drift check | N/A: no `db-change` label, no Alembic revision |

Flaky note: an earlier run in this session showed 3 failures in `test_chat_api.py` (psycopg connection errors, 192 skipped) while the Postgres container was restarting. After the container was healthy, the re-run was fully green. No code changed between the two runs.

## Scenario Coverage

| Spec scenario | Test |
| --- | --- |
| document-ingestion: Unsupported type | `test_error_map.py::test_unsupported_file_type_415` (unchanged; message passes `safe_parse_message` unchanged, `test_core_errors.py::test_safe_parse_message_keeps_fixed_text`) |
| document-ingestion: Corrupt PDF | `test_error_map.py::test_parse_error_422` (body + `caplog` cause); `test_pdf_connector.py` |
| document-ingestion: Corrupt DOCX (fixed message) | `test_error_map.py::test_corrupt_docx_422` |
| document-ingestion: Parse error message containing a path or traceback | `test_error_map.py::test_parse_error_with_path_gets_fallback_422`; `test_core_errors.py::test_safe_parse_message_replaces_internals` |
| sample-documents: All samples indexed | `test_documents_api.py::test_samples_all_indexed`; `test_documents_service.py::test_samples_run_in_sorted_order` |
| sample-documents: Idempotent | `test_documents_api.py::test_samples_idempotent` |
| sample-documents: One sample fails to parse | `test_documents_api.py::test_samples_corrupt_file_in_failed`, `::test_samples_path_in_parse_error_gets_fallback_reason`; `test_documents_service.py::test_samples_collect_unsupported_and_parse_errors`, `::test_samples_replace_a_path_in_the_reason_and_log_it` |
| sample-documents: Samples directory missing | `test_documents_api.py::test_samples_dir_missing_404`; `test_documents_service.py::test_missing_samples_directory_is_not_found` (both check `caplog` for the path) |

## Eval Results

N/A per eval-plan (only error text changes).

## Deviations

- Bodies changed on purpose (old -> new):
  - `test_parse_error_422`: `{"detail": "unreadable PDF: Stream has ended unexpectedly"}` -> `{"detail": "unreadable PDF"}` (cause now in the log).
  - Samples 404 (API and service tests): `samples directory not found: <path>` -> `samples directory not found` (path now in the log).
- Commit split: the `test_parse_error_422` assertion changed in task 1.2's commit (the source change breaks it, and every commit stays green); task 2.1 added `caplog` and `_no_internals`.
- `ParseError` moved out of `ERROR_STATUS` into its own handler (`handle_parse_error`); 422 still asserted.
- Docs beyond task 3.1: `backend-development-guide.md` example and the 404/samples wording in the connector guide updated (AGENTS.md rule 7); a log-retention note added to the connector guide (no operations page exists).
- Known gap (design Risks): relative paths such as `data/x.pdf` are not caught by `INTERNALS`.

## Verdict

PASS
