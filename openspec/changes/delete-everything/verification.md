## Checks Run

Run in this session on `feat/191-delete-everything` (worktree `plumbline-191`), Postgres on port 5491, default test timeouts, both suites end to end.

| Command | Result |
| --- | --- |
| `uv run ruff check .` (backend/) | pass |
| `uv run ruff format --check .` (backend/) | pass, 174 files formatted |
| `uv run python -m pytest -n auto -q` (backend/) | pass: 925 passed, 1 skipped, 84.8 s |
| `npm run lint` (frontend/, from `D:\...`) | pass |
| `npm run build` (frontend/) | pass (existing chunk-size warning only) |
| `npm test` (frontend/, from `D:\...`) | pass: 69 files, 607 tests, 112.5 s |
| `openspec validate delete-everything` | valid |
| `mkdocs build --strict` | pass |
| `python scripts/check_links.py` | links ok (476 files) |
| Drift check | not run: no `db-change` label and no Alembic revision or model change (design: "No migration and no new index") |

No load-related timeout and no flaky retry in this run. Earlier subagent runs saw intermittent timeouts (`test_job_lifespan`, `chat/scope.dom.test.tsx`) on this slow machine; none recurred here.

## Scenario Coverage

| Spec scenario | Test |
| --- | --- |
| app-shell: Open Settings | `shell/Sidebar.test.tsx` "links Settings at the bottom, above the model card and Docs, current only on that page"; `shell/AppShell.test.tsx` "shows the Settings page, with the chat mounted but hidden, on the settings page only"; `shell/route.test.ts` |
| History deleted, documents kept | `test_data_api.py::test_history_is_deleted_and_documents_are_kept` |
| Documents too | `test_data_api.py::test_include_documents_also_deletes_what_they_own_and_keeps_collections` |
| No confirmation, no delete | `test_data_api.py::test_a_missing_or_different_confirm_is_422_and_deletes_nothing`, `::test_no_body_is_422_and_deletes_nothing` |
| Not JSON, no delete | `test_data_api.py::test_a_json_body_not_sent_as_json_is_422_and_deletes_nothing`; `::test_a_cross_site_preflight_gets_no_allow_origin` |
| Active job survives | `test_data_api.py::test_a_running_job_survives_and_finishes` (`recheck_all`); `test_starter_questions_sweep.py::test_delete_everything_with_documents_during_a_job_neither_fails_it_nor_stores_questions` (`starter_questions`) |
| Safe response | `test_response_bytes.py::test_delete_everything`; `test_openapi_contract.py` with the regenerated `fixtures/openapi.json` |
| Pruned on finish | `test_job_runner.py::test_finishing_a_job_keeps_the_20_newest_finished_of_its_kind`; `::test_failing_a_stale_row_at_submit_prunes` |
| Interrupted at startup | `test_job_runner.py::test_recover_interrupted_fails_queued_and_running` (stuck rows become `failed`, "interrupted by restart"); `::test_recover_interrupted_prunes_finished_rows` |
| Confirm by typing | `settings/settings.dom.test.tsx` "the delete button stays disabled until the field equals the phrase exactly", "typing the phrase and pressing Delete sends the request once...", "Enter in the field submits only once the phrase matches" |
| Cancel | `settings/settings.dom.test.tsx` "Escape and Cancel close it without sending anything, and a reopened dialog starts empty" |
| After the delete | `settings/delete-everything.dom.test.tsx` "after deleting history from a saved chat: success message, empty new chat, All documents, lists refreshed", "after deleting documents too: ..." |

All 12 scenarios have a test. Not a scenario but covered: a 404 for a stored Re-check all job drops the id with no error (`unanswered/useRecheckAllJob.dom.test.tsx`).

## Eval Results

N/A per eval-plan (no retrieval, prompt or answer change).

## Deviations

- Task 1.2 also regenerated `tests/fixtures/openapi.json` and added `/data` to `frontend/dev-proxy.json` (task 1.3 names only the fixture); otherwise `test_openapi_contract` and `test_dev_proxy` fail on that commit.
- FastAPI 0.163.1 already returns 422 for a `text/plain` body, so no content-type dependency was added (design allowed for one). Pinned by a test; version-dependent.
- Task 1.4 is test-only: `starter_questions/service.py` already skips a deleted document.
- Success message is an inline `role="status"` line, not a toast: #212 is not in this branch. Marked in `AppShell.tsx` "#212 replaces this with a success toast".
- The a11y colour-literal source check now strips `/* ... */` comments, so the "#212" comment is not read as a hex colour.
- Commit `docs: ...` (3.1) uses the type `docs`, not `feat(docs)`; approved.
- The CORS point is tested against the server only (405, no `access-control-*` headers), not in a browser.
- Unhandled by choice: a job-finish prune and delete-everything could in theory deadlock on overlapping finished rows (a retryable 500 or a logged "could not record"). Not tested.
- Environment: during task 3.1 the docs requirements were pip-installed into the global Python, before the rule that installs go in a venv inside the worktree. From now on use a venv in the worktree. Also `npm ci`, `uv sync --extra ollama`, and a throwaway Postgres (`docker compose -p plumbline191`, port 5491).
- Browser check in light and dark: owner to do; dev server started, steps in the hand-off.

## Verdict

PASS
