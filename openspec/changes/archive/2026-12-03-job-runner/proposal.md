Issue: #101

Design: "Plumbline Backend LLD: Package Structure for Scale", migration step 8. Builds on #94 (unanswered package) and #100 (connection pool and lifespan), both merged.

## Why

Re-check all runs as a loop in the browser, one `POST /unanswered/{id}/recheck` at a time. On a CPU-only laptop the run is slow, stops when the person leaves the page, and the server cannot report progress. Later long work (sample indexing, re-index F43) needs the same thing.

## What Changes

- **`jobs` table** (Alembic `0008_jobs`, mirrored in `datamodel/models/plumbline/`): `public_id` `job_<ULID>`, `kind` (`recheck_all`), `state` (`queued`, `running`, `succeeded`, `failed`), `done`, `total`, `payload`, `result`, `error` (fixed text only), `created_at`, `started_at`, `finished_at`. A **partial unique index** `UNIQUE (kind) WHERE state IN ('queued', 'running')` makes "one active job per kind" a database rule.
- **`JobRunner` protocol** in `core/protocols.py`: `submit(kind, payload) -> tuple[str, bool]` (the public job id and whether it was created; the active job's id if one of that kind is queued or running; widened from the issue's bare id so the route can tell 202 from 200 without a racy second query) and `status(job_id) -> dict | None`.
- **`InProcessJobRunner`** in `infra/jobs.py`: owns the `jobs` SQL; one worker thread (`ThreadPoolExecutor(max_workers=1)`); each job borrows its own pool connection; handlers registered per kind in the composition root. Submit inserts with `ON CONFLICT DO NOTHING` and selects the active job when nothing was inserted (no caught exception inside a transaction).
- **Lifespan**: at startup, `queued`/`running` jobs are marked `failed` ("interrupted by restart"); the executor shuts down in the lifespan's `finally`.
- **Re-check all on the runner**: `POST /unanswered/recheck-all` with `{"days": 7|30|90|null}` snapshots the open group ids the list shows (same range rule, same 100 cap) into `payload` and returns **202** `{"job_id"}`, or **200** with the active job's id. `unanswered.service.recheck_all` loops the existing per-row re-check, counts a dismissed or failing row as failed and goes on, and reports progress after each row. Result: `{"resolved": n, "still": n, "failed": [ids]}`.
- **`features/jobs/`** (routes, service, schemas; no `repo.py`): `GET /jobs/{job_id}` returns `id`, `kind`, `state`, `done`, `total`, `result`, `error`, `created_at`, `finished_at`; unknown id 404 `{"detail": "Job not found"}`. Features reach the runner only through the protocol (`api/deps.get_job_runner`).
- **UI**: Re-check all submits, keeps the job id in `sessionStorage`, polls `GET /jobs/{id}` every second until the job ends, announces "Re-checking 2 of 5", then "Re-checked 5 questions: 2 now answered, 1 failed", refreshes the list and marks failed rows. Leaving the page stops polling, not the job; returning resumes it.
- **Docs**: ADR 0005 settles its job-runner OPEN QUESTION (a table, one process, one worker thread; queues decided in F43) and records that background jobs assume a single API process; deployment notes in the architecture overview; backend and frontend guides.

Settles the issue's open questions with its own assumptions: a table on one machine (F43 decides on a queue); interrupted jobs are marked failed at startup and can be resubmitted; sample indexing and re-index move later, one issue each.

## Non-Goals

- An external queue or worker process; multiple API processes; moving sample indexing or re-index onto jobs; cancelling a job; an endpoint that finds the active job; changing single-row Re-check.

## Capabilities

### New

- `background-jobs`: submit, status, one active job per kind, restart recovery, protocol-only access from features.

### Modified

- `unanswered-questions`: "Re-check all" becomes submit-then-poll on the server.

## Risk

| Area | Yes/No | Note |
| --- | --- | --- |
| Answer quality (retrieval, ranking, chunking, embeddings, prompts, graph) | No | The per-row re-check and the graph are reused unchanged. |
| Connector / ingestion | No | |
| Auth / document ACLs | No | |
| Public API or stream contract | Yes | New `POST /unanswered/recheck-all` and `GET /jobs/{job_id}`; the client-driven Re-check all loop from #61 is replaced. |
| Persistence / migration | Yes | New `jobs` table and partial unique index (`0008_jobs`), with the datamodel mirror. |
| New external dependency or service | No | Stdlib `concurrent.futures` only. |

## Impact

`backend/migrations/versions/0008_jobs.py`, `datamodel/models/plumbline/domains/rag/tables/jobs.yaml`, new `backend/src/plumbline/core/protocols.py`, new `infra/jobs.py`, `api/app.py` (lifespan), `api/deps.py`, `features/unanswered/{routes,service,schemas}.py`, new `features/jobs/`, `tests/test_boundaries.py`, backend tests; `frontend/src/unanswered/` (api, page, polling); `docs/adr/0005-backend-feature-packages.md`, `docs/architecture/overview.md`, `docs/guides/backend-development-guide.md`, `docs/guides/frontend-development-guide.md`.
