## 1. Storage and runner

- [x] 1.1 Alembic `0008_jobs`: the `jobs` table and `jobs_one_active_per_kind` partial unique index from `design.md`; the same in `datamodel/models/plumbline/domains/rag/tables/jobs.yaml` (`where:` on the index), `make validate` and the drift check. Migration tests: the index refuses a second active job of a kind and allows one after the first finishes; checks refuse an unknown kind or state; downgrade drops the table.
- [x] 1.2 `core/protocols.py` `JobRunner` (`submit -> (job_id, created)`, `status`). If #99 created the file first, add to it.
- [x] 1.3 `infra/jobs.py` `InProcessJobRunner`: `submit` (`ON CONFLICT DO NOTHING` then select the active job), worker (running, progress callback, succeeded/failed with fixed `error`, exception logged), `status`, `recover_interrupted`, `shutdown`. Tests on the test database with fake handlers: progress mid-run then `succeeded`; raising handler gives `failed`/`job failed` and is logged; recovery; **two concurrent submits create one row and return the same id**; `INTERNALS` finds nothing in `error` or `result` when the handler raised with a path.

## 2. API

- [x] 2.1 Lifespan: build the runner after the pool with the `recheck_all` handler, `recover_interrupted` (logged and skipped if Postgres is down), `app.state.job_runner`; shut the runner down then close the pool in `finally`. `api/deps.get_job_runner`.
- [ ] 2.2 `features/unanswered`: `recheck_all` (loops the existing `recheck`, failed ids, progress) and `start_recheck_all` (snapshot ids with the list's range rule and cap into `payload`); `POST /unanswered/recheck-all` 202/200. Unit tests with fake repo and graph; API tests for 202, then 200 with the same id while running.
- [ ] 2.3 `features/jobs/` (routes, service, schemas; no `repo.py`): `GET /jobs/{job_id}`, `NotFound("Job not found")`. API tests: shape, unknown id 404 body, and `GET /health` and `GET /unanswered` respond while a job is held mid-run. `test_boundaries.py`: `jobs` in `FEATURE_PACKAGES`, and no file under `features/` imports `plumbline.infra` (shown failing once). The OpenAPI fixture gains the two new paths and nothing else changes.

## 3. UI

- [ ] 3.1 `frontend/src/unanswered/api.ts` `startRecheckAll(days)` and `getJob(id)`; a polling hook (1 s, `sessionStorage` job id, resume on mount, stop polling on unmount, stop at the end). Tests with fake timers.
- [ ] 3.2 `UnansweredPage.tsx`: Re-check all uses the hook; progress and summary text in the existing polite live region; refresh the list and mark `result.failed` rows at the end; a failed job shows "Re-check all stopped. Try again." Tests for the texts and the announcement; progress and summary text at 4.5:1 contrast in both themes.

## 4. Docs

- [ ] 4.1 ADR 0005: the job-runner OPEN QUESTION becomes a decision (a table, one API process, one worker thread; queues decided in F43); background jobs assume a single API process. `docs/architecture/overview.md`: the jobs table, the two endpoints, the Re-check all flow, and the single-process deployment note. Backend and frontend guides where Re-check all or long work is described.
