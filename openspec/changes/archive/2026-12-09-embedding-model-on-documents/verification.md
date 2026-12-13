## Checks Run

All run in this session, from the `plumbline-187` worktree at the head after commit `cd74b3a`.

| Command | Result |
| --- | --- |
| `cd backend && uv run ruff check .` | All checks passed |
| `cd backend && uv run ruff format --check .` | 167 files already formatted |
| `cd backend && uv run python -m pytest -q -rs` (Postgres up) | 894 passed, 1 skipped (`test_models.py:67`, needs Ollama env) in 227 s; re-run after merging `origin/main` (#185, which also changes the test setup): 894 passed, 1 skipped in 137 s, ruff check and format clean. Frontend not re-run after the merge: it touched no frontend file |
| `cd frontend && npm run lint` | exit 0 |
| `cd frontend && npm run build` | tsc + vite built (chunk-size notice only) |
| `cd frontend && npm test` | 63 files, 515 tests passed (after the toast and sidebar marker commits) |
| `cd datamodel && uv run pytest -q -rs` | 47 passed, 4 skipped (Postgres tests; `DATAMODEL_TEST_DATABASE_URL` not set) |
| `tools/validate.py --model models/plumbline` | 1 domains, 11 tables, 0 errors |
| `tools/ddl.py --model models/plumbline` with `PLUMBLINE_EMBEDDING_DIM=8`, loaded into a fresh db with `vector` | loaded, `ON_ERROR_STOP` clean |
| `alembic upgrade head` (dim 8) into a second fresh db, then `tools/drift.py <alembic-db> <yaml-db>` (psql routed through `docker exec`, no host `psql`) | `no drift`, exit 0 |
| Same drift run after `ALTER TABLE documents DROP COLUMN embedding_model` on the YAML db (negative control) | `table documents: column embedding_model only in alembic`, exit 1 |
| `mkdocs build --strict` | built, exit 0 |
| `python scripts/check_links.py` | links ok (454 files) |
| `uvx pre-commit run --all-files` | all hooks passed (incl. typos), exit 0 |
| `openspec validate embedding-model-on-documents` | valid |
| `openspec validate --all` | 26 passed, 0 failed |

Not run: the `plumbline-drift` CI job itself (pending CI; the local run above used the same `drift.py`), the datamodel Postgres-backed pytest cases, and the Ollama-backed test.

## Scenario Coverage

| Spec scenario | Test |
| --- | --- |
| Recorded at indexing | `test_ingestion.py::test_the_configured_model_is_recorded`; `test_documents_api.py::test_upload_records_the_configured_model`; `test_runner.py::test_the_runner_records_the_configured_embedding_model` |
| Migration | `test_migrations.py::test_embedding_model_is_nullable_and_existing_rows_stay_null`, `::test_downgrade_0011_drops_embedding_model` |
| Drift | local `drift.py` run above (no drift, control fires); `datamodel/tests/test_plumbline_model.py` expected columns; CI `plumbline-drift` pending |
| NULL rows filled | `test_job_lifespan.py::test_startup_records_the_model_on_unrecorded_documents_and_logs_the_count`, `::test_a_second_start_changes_and_logs_nothing`, `::test_a_later_start_with_another_model_leaves_ids_and_is_a_mismatch`, `::test_no_configured_model_skips_the_fill` |
| Fill skipped | `test_job_lifespan.py::test_no_fill_is_attempted_after_a_failed_recovery`, `::test_a_timed_out_fill_leaves_the_rows_null_and_the_next_start_fills_them` |
| Mixed library | `test_ingestion.py::test_a_mixed_library_is_refused_and_names_every_indexed_model`, `::test_is_mismatch` |
| Empty library | `test_ingestion.py::test_an_empty_library_is_accepted`, `::test_is_mismatch` |
| Exact ids | `test_ingestion.py::test_ids_are_compared_as_exact_strings` |
| Upload refused | `test_ingestion.py::test_a_mismatch_refuses_before_parse_embed_and_write`; `test_documents_api.py::test_upload_is_refused_on_a_mismatch_and_stores_nothing`; `test_core_errors.py::test_embedding_model_mismatch_409_carries_its_code` |
| Samples refused | `test_documents_api.py::test_samples_are_refused_on_a_mismatch` |
| Other errors unchanged | `test_core_errors.py::test_errors_without_a_code_send_only_detail` (every `ERROR_STATUS` class); unchanged exact-body tests in `test_error_map.py` and `test_response_bytes.py`; `test_closed_sets.py::test_every_error_code_is_in_the_closed_set` |
| Status reports a mismatch | `test_documents_api.py::test_embedding_status`, `::test_embedding_status_calls_no_model`; `test_response_bytes.py::test_embedding_status`; OpenAPI fixture `tests/fixtures/openapi.json` |
| Chat toast, Toast persistence, Sidebar marker, Announcement (the spec was updated from "banner" to the built toast and marker before archive) | `EmbeddingMismatchToast.test.tsx`, `EmbeddingMismatchToast.dom.test.tsx`, `Sidebar.test.tsx` (marker), `embeddingMarker.dom.test.tsx` (marker, dismiss, reopen, no auto-hide, no focus move); `AppShell.test.tsx` "names both models on a mismatch and leaves the chat in place"; `embeddingStatus.dom.test.tsx` (3 tests) |
| Upload screen | `upload/api.test.ts` "shows both models and the fix ... chosen by its code" and "does not go by the message text" |

Gap: none uncovered by a test. Markup and colour tokens are tested; the in-browser look (contrast, wrapping, light and dark) is covered only by the manual check below.

## Eval Results

N/A per eval-plan: no retrieval, ranking, prompt or answer change. The pass rule is the suites, the OpenAPI and response-bytes tests, and `plumbline-drift`; the suites and tests pass locally, drift passes locally and is pending in CI.

## Deviations

- `ingest(embedding_model: str | None)`: `None` (no model configured) skips the check and stores NULL (design: no check when none is configured; the NULL is the implementation choice).
- Status route reaches the documents service through a dependency in `api/deps.py`, not directly from `features/system`, because the ADR 0005 boundary test allows a routes file to import only its own service.
- Extra commit `6c55dec` adds `embedding_model` to the datamodel test's expected columns, missed in 1.1.
- The chat-page "banner" in the spec and tasks is a dismissible toast (fixed bottom right, full width above the composer below sm, styled after the App Shell design artifact). Dismissal is held in `AppShell` per mismatch, so it survives switching chats and shows again for a different mismatch. A sidebar model-card marker, "Embeddings don't match", stays while the status is a mismatch and reopens the toast. The spec text still says banner; update it with `/opsx:update` if you want them to agree.
- Startup fill logs at WARNING (INFO is dropped by the app's default logging).
- Pending, not passed: `plumbline-drift` in CI.
- Manual browser check by the user covered the toast (light and dark) and the 409 message on the Documents page, before the sidebar marker and the phone layout were added. Pending: a recheck of the final toast, the marker and the phone layout (`max-sm:bottom-32` above the composer is a guess until seen). At a 1080 px-high window the toast covers part of the third starter question's arrow.
- UNVERIFIED: that Ollama treats `x` and `x:latest` as one model; the docs word it conditionally.

## Verdict

PASS (local checks, re-run after the last commit). Open before merge: `plumbline-drift` green in CI and the browser recheck above.
