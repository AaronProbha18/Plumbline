## Task
3.1 `documents.service.upload` and `index_samples` take the `JobRunner` and submit `starter_questions` after an ingest with `created: True`; routes pass `get_job_runner`. Tests: upload returns with the job queued, not finished; a duplicate upload submits nothing; index-samples submits once.

## Scope
- Guides read: backend development guide (1.1, 1.6, 2.7, 8), `design.md` "Submitting", `core/protocols.py`.
- `service.upload(conn, data, filename, connectors, embeddings, runner, collection_id=None)` and `service.index_samples(conn, directory, connectors, embeddings, runner)`. `upload` submits right after `ingest` returns `created`, before the collection add (the document is already committed; a later collection failure must not skip the job). `index_samples` submits once after the loop when any file was `created`.
- A failing `submit` is logged (`log.exception`) and does not fail the upload: the document is stored and the next sweep picks it up.
- Routes take `Runner` from `api.deps` (already exists, `get_job_runner`).
- All callers: only the two routes call them (grep). Tests updated: `test_documents_service.py`, `test_documents_api.py`, `test_collections_api.py`, `test_error_map.py` (their clients now override `get_job_runner`, since `app.state.job_runner` exists only inside the lifespan), `test_response_bytes.py` (its real runner gets a no-op `starter_questions` handler so uploads do not leave failed jobs).
- Guide 2.7: one sentence on the job.

## Not in scope
- The endpoint (3.2); overview docs (4.1).

## Files
| File | Change |
| --- | --- |
| `backend/src/plumbline/features/documents/service.py`, `routes.py` | runner parameter, submit |
| `backend/tests/fake_jobs.py` | new `FakeJobRunner` |
| `backend/tests/test_documents_service.py`, `test_documents_api.py`, `test_collections_api.py`, `test_error_map.py`, `test_response_bytes.py` | new signature, new tests, runner override |
| `docs/guides/backend-development-guide.md` | 2.7 sentence |

## Tests
- Unit: created upload submits once; duplicate, unknown collection and failed ingest submit nothing; a submit error is logged and the upload still returns; samples submit once after all files, none when all duplicates or all failed.
- API: upload returns 201 while the job is queued or running (blocked handler), then it finishes; a duplicate upload adds no submit; two index-samples calls submit once.

## Checks to run
- `cd backend && uv run ruff check . && uv run ruff format --check . && uv run python -m pytest -q -rs`
- `uvx pre-commit run --files <changed files>`

## Risks / Questions
- `index_samples` submits only after the loop: a non-parse error mid-loop (a 500) leaves earlier new documents for the next sweep.
