## Checks Run

Postgres: `plumbline-db-1` (pgvector, pg18) via `docker compose up -d db`.

| Command | Result |
| --- | --- |
| `uv run ruff check .` (backend/) | All checks passed |
| `uv run ruff format --check .` (backend/) | 74 files already formatted |
| `uv run python -m pytest -q` (backend/; Windows form of `uv run pytest`) | 334 passed, 1 skipped (db tests ran) |
| `npm run lint` (frontend/) | clean (oxlint, no findings) |
| `npm run build` (frontend/) | built; only the existing chunk-size notice |
| `npm test` (frontend/, from `D:\...`) | 50 files, 422 tests passed (re-run after the design alignment and review fixes; lint, build and tests clean) |
| `PYTHONPATH=tools uv run python tools/validate.py` (datamodel/) | 1 domain, 8 tables, 0 errors |
| `uv run python -m pytest -q -rs` (datamodel/) | 47 passed, 4 skipped (`psql` not on PATH; `test_drift.py` and `test_postgres.py` DB tests) |
| Drift check: `alembic upgrade head` on one DB (`PLUMBLINE_EMBEDDING_DIM=8`), `tools/ddl.py --model models/plumbline` loaded into a second DB, then `tools/drift.py` on the two | `no drift`, exit 0. `psql` was run through `docker exec` into the pg18 container; both scratch DBs dropped afterwards. CI's `plumbline-drift` job must still be green on the PR. |
| `openspec validate --all` | 17 passed, 0 failed |
| `mkdocs build --strict` | NOT RUN: mkdocs is not installed here. The change edits `docs/architecture/overview.md` and the frontend guide; the CI docs gate must pass. |

## Scenario Coverage

| Spec scenario | Test |
| --- | --- |
| Create a collection | `test_collections_api.py::test_create_trims_and_lists_with_count`, `test_invalid_name_is_422`, `test_name_of_100_characters_is_accepted`; `collections.dom.test.tsx` "New collection adds it to the panel and selects it" |
| Unknown or duplicate | `test_duplicate_ignoring_case_is_409_without_details`, `test_unknown_id_is_404`, `test_membership_404_for_either_unknown_id`, `test_unknown_collection_is_404_before_ingestion` |
| Document in two collections | `test_membership_is_idempotent_and_shows_on_documents`; `rows.dom.test.tsx` "the row menu has a checkbox per collection and toggling it updates the chips and counts" |
| Delete a collection | `test_delete_removes_the_collection_but_not_its_documents`; `collections.dom.test.tsx` "Delete asks first, then removes the collection and returns to All documents" |
| Delete a document | `test_counts_drop_when_a_document_is_deleted` |
| Filter and upload into a collection | `documents.dom.test.tsx` "the collections panel filters the list and announces the current collection"; `collections.dom.test.tsx` "an upload with a collection selected sends collection_id and refreshes the list and counts"; backend `test_upload_into_a_collection_joins_it`, `test_duplicate_upload_adds_the_existing_document`, `test_samples_stay_unsorted` |
| Keyboard and contrast | `rows.dom.test.tsx` "the menu works by keyboard...", `documents.dom.test.tsx` "the panel buttons are reachable by keyboard"; contrast: `design-tokens.test.ts` "measures every text colour the collections panel, chips and menus use" (every text colour must be a measured pair, checked at 4.5:1 in light and dark) |

## Eval Results

N/A per eval-plan (collections do not touch retrieval, prompts, the graph or refusal logic).

## Deviations

- Design amended during the run (committed before implementation): `document_collections` has a surrogate `id` plus a unique pair, and task 1.1 was added to extend the datamodel toolkit for the `lower(name)` expression index.
- Task 4.1 was finished by the orchestrator after the sub-agent stalled; its docs diff was reviewed and committed. The first draft cited an invented open-question id (`OQ-COLLECTIONS-001`); it was removed.
- Look at it (REVIEW.md, frontend): the Documents page was viewed in the browser, light and dark mode, and confirmed by the user, including the row menu's Base UI group parts (UNVERIFIED note removed).
- After verify: the Documents page was restyled to the Plumbline design (tokens only, five `style(frontend)` commits) and the review findings were applied (shared `Icon`, UNVERIFIED note on Base UI menu group parts). Only frontend files changed since the backend, datamodel and drift runs, so only the frontend checks were re-run.
- Contrast gap found by the first verify run was fixed in commit `test(frontend): measure contrast ...`; only the frontend test file changed, so only the frontend checks were re-run.
- The 4 skipped datamodel tests were not run (no `psql` on PATH); the drift check above covers the same comparison.

## Verdict

PASS

- Before PR: run `mkdocs build --strict` (not installed locally; CI gate) and see `plumbline-drift` green.
