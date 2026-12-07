Issue: #156

## Why

#144's sweep runs only after an ingest that creates a document. A document committed after the sweep's last query but before the job finishes is handed the still-active job by `submit`, and waits for the next upload; so does a library indexed before #144, and so do documents left unprocessed by a sweep that was running when the app stopped. Submitting the sweep once at startup closes all three gaps without changing the runner.

## What Changes

- **`starter_questions.service.has_unprocessed(conn) -> bool`**: `repo.next_unprocessed(conn) is not None` (no new SQL).
- **`api/app.py` lifespan**, after `recover_interrupted()`:
  - only if recovery succeeded (a failed recovery means Postgres is down: log one line, skip the check);
  - take a connection with `STARTUP_DB_WAIT` (1 s), recovery's wait made public in `infra/jobs.py` and imported by `app.py`, so both startup steps share one value instead of two that could drift; not the pool's default, so a slow pool cannot add the default wait to startup;
  - if `has_unprocessed`, `runner.submit("starter_questions", {})`; if nothing is pending, submit nothing (no job row per restart);
  - any exception (pool timeout, query, submit) is logged with its stack trace and startup continues; startup never waits for the job.
- **Interrupted sweep**: recovery marks a `running` sweep failed; the check then sees its unprocessed documents and queues a fresh sweep.
- **Spec**: `starter-questions` gains a requirement for the startup sweep.

## Confirmed Low-Risk

Startup wiring only: the runner, the sweep, the API contract, persistence, retrieval and prompts are unchanged. Answer quality: No. The one-process assumption of the runner (#101) holds because the submit follows `recover_interrupted`.

## Impact

- `backend/src/plumbline/api/app.py`, `backend/src/plumbline/infra/jobs.py` (the public `STARTUP_DB_WAIT`), `backend/src/plumbline/features/starter_questions/service.py`
- `backend/tests/test_job_lifespan.py`
- `docs/architecture/overview.md` (startup steps)
