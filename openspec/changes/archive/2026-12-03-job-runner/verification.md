## Checks Run

Run on `a365bc6` (tip of `feat/101-job-runner`), Windows, Postgres (pgvector) up via `docker compose`.

| Command | Result |
| --- | --- |
| `uv run ruff check .` (backend/) | All checks passed |
| `uv run ruff format --check .` (backend/) | 139 files already formatted |
| `uv run python -m pytest -q` (backend/, full suite) | 539 passed, 1 skipped |
| `npm run lint` (frontend/) | clean (oxlint, no output) |
| `npm run build` (frontend/, tsc + vite) | built; only the existing chunk-size note |
| `npm test` (frontend/, from `D:\`) | 55 files, 464 tests passed |
| `PYTHONPATH=tools uv run python tools/validate.py` (datamodel/) | 1 domains, 9 tables, 0 errors |
| `PLUMBLINE_EMBEDDING_DIM=8 uv run python tools/ddl.py` (datamodel/) | wrote schema.sql (9 tables); working tree stays clean |
| `uv run pytest -q -rs` (datamodel/) | 47 passed, 4 skipped (need `DATAMODEL_TEST_DATABASE_URL` and psql, not available here) |
| Drift check, local substitute: `datamodel/tools/drift.py` snapshot/diff on throwaway DBs, Alembic head vs generated `schema.sql`, psql call replaced by psycopg | no drift |
| `mkdocs build --strict` | built, no warnings |
| `openspec validate job-runner` | Change 'job-runner' is valid |

`make` and `psql` are not installed here, so the `make validate test` targets were run as their underlying commands. **The real `plumbline-drift` CI job has not run: PENDING CI (runs on push).** The local drift run is not a substitute for it.

## Scenario Coverage

| Spec scenario | Test |
| --- | --- |
| background-jobs: Progress until done | `test_job_runner.py::test_progress_then_succeeded` |
| background-jobs: Unknown job | `test_job_runner.py::test_unknown_job_has_no_status`; `test_jobs_api.py::test_unknown_job_is_404_without_details` |
| background-jobs: Concurrent submits | `test_job_runner.py::test_two_concurrent_submits_create_one_job`; `test_migrations.py` active-job index tests |
| background-jobs: Handler raises | `test_job_runner.py::test_raising_handler_fails_with_fixed_error_and_is_logged`; `test_jobs_api.py::test_failed_job_shows_a_fixed_error_and_no_internals` |
| background-jobs: App restarts during a job | `test_job_runner.py::test_recover_interrupted_fails_queued_and_running`; `test_job_lifespan.py::test_startup_fails_jobs_the_last_run_left_active`; `test_submit_fails_an_active_row_of_another_process` |
| background-jobs: Chat and pages during a job | `test_jobs_api.py::test_other_endpoints_respond_while_a_job_is_held_mid_run` |
| background-jobs: Boundary test | `test_boundaries.py::test_no_feature_file_imports_infra` (shown failing once on a deliberate violating import, then reverted) |
| unanswered-questions: One at a time with progress | `unanswered.dom.test.tsx` "Re-check all starts one job, announces its progress and ends with the summary and the failed row"; `useRecheckAllJob.dom.test.tsx` "start posts the range, stores the id and polls every second..." |
| unanswered-questions: Leaving and returning | `unanswered.dom.test.tsx` "leaving the page stops polling, and coming back in the same tab resumes the progress"; hook tests "on mount it resumes the id..." and "unmounting stops polling..." |
| unanswered-questions: One run at a time | `test_unanswered_api.py::test_recheck_all_is_202_then_200_with_the_same_id_while_running`; hook test "starting while one runs joins the same job" |
| unanswered-questions: A row fails | `test_unanswered_service.py::test_recheck_all_goes_on_after_a_failing_recheck`; `test_unanswered_api.py::test_recheck_all_job_rechecks_each_row_and_survives_a_failing_one`; dom test above (failed row marked) |

Mapping was done by test name and the sub-agent's report, not by re-reading each scenario's Given/When/Then against its test body. The scenario heading is the evidence of intent here, so treat the match as by name.

Also covered, beyond the scenarios: 3-attempt cap on `submit`, failed final update is logged, shutdown stops at the next `progress()`, the 404 / fourth-failure stop rule with 1 s, 2 s, 4 s waits in the polling hook.

## Eval Results

N/A per eval-plan: no retrieval, ranking, chunking, embedding, prompt or graph code changed (the issue has no `answer-quality-change` label).

## Deviations

- Design `runner_id` (added after the decision review, not in the original `design.md`): `jobs.runner_id text NULL`, set at INSERT. `submit` fails a stale active row of another process ("interrupted by restart") and inserts again, at most 3 attempts, then raises `RuntimeError`. `text`, not `uuid`, because the datamodel toolkit rejects `uuid`. `design.md` was updated in the same commit.
- Backoff: the user's rule was "three failures in a row, backing off 1 s, 2 s, 4 s". Read as three retries: the hook waits 1 s, 2 s, then 4 s and stops on the fourth failure in a row (`MAX_FAILURES = 4`), or at once on a 404.
- `test_pool.py::test_unavailable_postgres_times_out_after_the_borrow_timeout` now times only the request, same 4.5 to 8 s bound (approved).
- `InProcessJobRunner` stops a running job at its next `progress()` call after shutdown (`_Stopping`); a handler that never calls `progress()` cannot be stopped. Recorded as a handler rule in the backend guide (approved).
- Added `make_retriever` and a `Runner` dependency alias in `api/deps.py` (approved).
- The 2.1 commit (`42c2ca9`) alone cannot run the `recheck_all` job kind: its handler calls `unanswered_service.recheck_all`, which arrives in 2.2 (`5230ffd`). Nothing can submit that kind before 2.2's route. Not a defect in the final branch.
- Contrast (task 3.2): no new test. Progress and summary text use `text-foreground`, which the existing design-tokens test measures in both themes. No rendered-page check.
- UI: jsdom tests, plus a manual run by the user against the real backend (Re-check all returned 202, the job was polled until it finished, the list refreshed). The user reports the UI looks right. Light and dark mode were not separately recorded by me.

## Verdict

PASS, with one item pending CI: the real `plumbline-drift` job. The local drift run found none.
