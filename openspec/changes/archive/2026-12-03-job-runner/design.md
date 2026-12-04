## Context

On `main` after #100: `create_app()` has a lifespan that opens a `psycopg_pool.ConnectionPool` (`infra/db.py` `make_pool`) on `app.state.pool`; `get_conn` borrows from it. `core/` has `errors.py` (with `INTERNALS` from #119), `ids.py`, `settings.py`; no `protocols.py` yet. `features/unanswered/service.recheck(conn, public_id, retriever, llm, threshold)` re-checks one group and raises `NotFound` or `Unavailable`. The frontend's `checkAll` (`UnansweredPage.tsx`) loops over the listed open rows, one request each, and aborts when the page unmounts. ADR 0005 lists "OPEN QUESTION: a job runner with a `jobs` table needs its own decision" and places `JobRunner` in `core` and the job runner in `infra`.

## Decisions

### Storage: one table, one process, one worker (triage decisions 2, 3)

- `jobs`: `id bigserial`, `public_id text UNIQUE` (`job_<ULID>`), `kind text NOT NULL CHECK (kind IN ('recheck_all'))`, `state text NOT NULL DEFAULT 'queued' CHECK (state IN ('queued', 'running', 'succeeded', 'failed'))`, `done int NOT NULL DEFAULT 0`, `total int NOT NULL DEFAULT 0`, `payload jsonb NOT NULL`, `result jsonb`, `error text`, `runner_id text` (nullable; one uuid4 per API process start, set at insert; text because the data-model toolkit has no uuid type), `created_at`, `started_at`, `finished_at`, `updated_at`.
- `CREATE UNIQUE INDEX jobs_one_active_per_kind ON jobs (kind) WHERE state IN ('queued', 'running')`. YAML: `indexes: [{columns: [kind], unique: true, where: "state IN ('queued', 'running')"}]` (`Index.where` exists in `datamodel/tools/schema.py`).
- ADR 0005's OPEN QUESTION becomes a decision: a Postgres table, one API process, one worker thread; F43 decides whether re-index needs a real queue.
- **Single-process limit (recorded in ADR 0005 and the overview's deployment notes; noted for F43)**: startup recovery marks every `queued`/`running` job failed, so with several API workers a restarting worker would fail another worker's live job. Background jobs assume one API process.

### Runner (triage decision 3)

```python
# core/protocols.py
class JobRunner(Protocol):
    def submit(self, kind: str, payload: dict) -> tuple[str, bool]: ...  # (job_id, created)
    def status(self, job_id: str) -> dict | None: ...
```

- `infra/jobs.py` `InProcessJobRunner(pool, handlers: dict[str, Handler])`, `Handler = Callable[[Connection, dict, Callable[[int, int], None]], dict]`.
- `submit`: `INSERT ... ON CONFLICT DO NOTHING RETURNING public_id` (the conflict target is the partial index: `ON CONFLICT (kind) WHERE state IN ('queued', 'running')`); when nothing is returned, `SELECT public_id FROM jobs WHERE kind = %s AND state IN ('queued', 'running')`. No exception is caught inside a transaction (ADR 0005 savepoint rule). A new row is handed to the executor; an existing one is not resubmitted.
- Worker: borrows a pool connection, sets `running`/`started_at`, calls the handler with a `progress(done, total)` callback that updates the row, then sets `succeeded` with `result`, or on any `Exception` logs it with the stack trace and sets `failed` with `error = "job failed"`. `error` is always fixed text: `"job failed"` or `"interrupted by restart"`.
- `submit`: inserts with this process's `runner_id`; on conflict, an active row with another `runner_id` (or NULL) is failed (`interrupted by restart`) and the insert retried, at most 3 attempts, then `RuntimeError`. This process's own active job is returned (`created=False`). The worker logs a failed final update (`log.exception`) and leaves the row `running`; it heals on the next submit or restart.
- `recover_interrupted()`: `UPDATE jobs SET state = 'failed', error = 'interrupted by restart', finished_at = now() WHERE state IN ('queued', 'running')`.
- `status(job_id)`: the public fields, or None.

### Lifespan (triage decision 3)

- After the pool opens: `runner = InProcessJobRunner(pool, {"recheck_all": <handler>})`, `runner.recover_interrupted()`, `app.state.job_runner = runner`; in `finally`: `runner.shutdown()` (executor shutdown, not waiting for a long job), then `pool.close()`. A job cut off at shutdown stays `running` and is marked failed at the next startup.
- Recovery needs the database; if Postgres is down at startup, recovery is logged and skipped (the app still starts, as #100 requires), and runs on the next start.
- The `recheck_all` handler is built in `api/app.py` (composition root) from the same model caches the routes use (`api/deps` embeddings and LLM for the settings), with a retriever over the job's own connection and `settings.abstain_threshold`.

### Re-check all (triage decisions 4, 5, 6)

- `POST /unanswered/recheck-all`, body `{"days": 7|30|90|null}` (same `InvalidDays` rule). The unanswered service snapshots the open group ids the list would show (same range, same `LIMIT` 100) and calls `runner.submit("recheck_all", {"days": days, "ids": ids})`. The route returns 202 `{"job_id"}` when `created` is true and 200 with the active job's id otherwise.
- `service.recheck_all(conn, payload, *, retriever, llm, threshold, progress) -> dict`: `progress(0, len(ids))`, then for each id the existing `recheck`; `NotFound` (dismissed since) or `Unavailable` adds the id to `failed`; `progress(i, total)` after each. Returns `{"resolved": n, "still": n, "failed": [ids]}`, public ids only.

### `features/jobs/` (triage decision 7)

- `routes.py` `GET /jobs/{job_id}` -> `service.status(runner, job_id)`; `service.py` raises `NotFound("Job not found")` when the runner returns None. `schemas.py` docstring only. No `repo.py` (the runner owns the SQL), so the #97 rule forbids `psycopg` in its service.
- `api/deps.get_job_runner(request)` returns `request.app.state.job_runner`, typed as `JobRunner`.
- Boundary: a new test that no file under `features/` imports `plumbline.infra` (criterion "features use the protocol"); `jobs` added to `FEATURE_PACKAGES`.

### UI (triage decision 8)

- `api.ts`: `startRecheckAll(days)` and `getJob(id)`.
- A polling hook: stores the job id in `sessionStorage` (`plumbline.recheckAllJob`), polls every 1 s until `succeeded`/`failed`, stops polling on unmount; on mount, resumes a stored id.
- Progress text in the existing polite live region: "Re-checking {done} of {total}"; at the end "Re-checked {total} questions: {resolved} now answered, {failed} failed" (singular forms as today), then refresh the list and mark `result.failed` rows with the existing error state. A `failed` job shows "Re-check all stopped. Try again."
- **Known gap (in the spec delta)**: a second tab, or a browser without the stored id, shows no progress until the person clicks Re-check all, which returns the active job's id and resumes polling. No "find the active job" endpoint is added.

### Tests (triage decisions 11)

- Migration: the index rejects a second active job of a kind and allows one after the first finishes; the checks reject unknown kind/state.
- Runner (real database, fake handlers): a handler blocked on an `Event` shows `running` with progress, then `succeeded` with its result; a raising handler gives `failed` with `error == "job failed"` and the exception logged; recovery marks `queued` and `running` failed.
- **Two concurrent submits** (two threads) create one row and return the same id.
- **No internals**: `INTERNALS` (from `core.errors`) finds nothing in a failed job's `error` or in `result`, including when the handler raised with a path in its message.
- API: 202 then 200 with the same id while running; `GET /jobs/{id}` shape; unknown id 404 `{"detail": "Job not found"}`; while a job is held mid-run, `GET /health` and `GET /unanswered` respond.
- `recheck_all` unit tests (fake repo and graph): counts, failed ids, progress calls.
- Frontend: hook with fake timers (polls, stops at the end, resumes from `sessionStorage`, stops on unmount); the summary text; live-region announcement. Contrast of the progress and summary text checked at 4.5:1 in both themes.

## Interfaces

```python
# features/unanswered/service.py
def start_recheck_all(conn, runner: JobRunner, days: int | None) -> tuple[str, bool]: ...  # (job_id, created)
def recheck_all(conn, payload: dict, *, retriever, llm, threshold: float,
                progress: Callable[[int, int], None]) -> dict: ...
# features/jobs/service.py
def status(runner: JobRunner, job_id: str) -> dict: ...  # NotFound
```

## Data

- `jobs` table and `jobs_one_active_per_kind` partial unique index (Alembic `0008_jobs`; `datamodel/models/plumbline/domains/rag/tables/jobs.yaml`).

## Risks / Open Questions

- Single API process only (recorded in ADR 0005); F43 decides on a queue.
- `submit` returns `(job_id, created)` rather than the bare id the issue names, so the route can tell 202 from 200 without a second, racy query.
