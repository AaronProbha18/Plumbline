## Task
2.3 The sweep handler (newest unprocessed first, re-query until none, result `{documents, generated, kept}`), registered in `api/app.py`. Tests: a document added mid-run is processed before the job finishes; a model error fails the job with `job failed`, leaves that document unprocessed and keeps earlier ones processed; a second sweep retries only the unprocessed one; a processed document with zero questions is never sent to the model again (the scripted model records calls).

## Scope
- Guides read: backend development guide (sections 1.2, 1.6, 8), `design.md` "The sweep and its race", `background-jobs` spec.
- `service.sweep(conn, llm, retriever, threshold, progress)`: loop `repo.next_unprocessed` (already newest first, returns the remaining count), `progress(done, done + remaining)` before each document and once at the end, `process_document` per document, result `{documents, generated, kept}`. A model error propagates, so the runner fails the job with `job failed`.
- `api/app.py`: `_starter_questions_handler(settings)` (same shape as `_recheck_all_handler`) registered under `starter_questions`.

## Not in scope
- Submitting the job (3.1), the endpoint (3.2).

## Files
| File | Change |
| --- | --- |
| `backend/src/plumbline/features/starter_questions/service.py` | add `sweep` |
| `backend/src/plumbline/api/app.py` | handler and registration |
| `backend/tests/test_starter_questions_sweep.py` | new, db tests; reuses helpers of `test_starter_questions_process.py` |

## Tests
- Newest first, result counts and progress `(0, n)` .. `(n, n)`.
- A document inserted during the first model call is processed in the same run.
- Model error through the real `InProcessJobRunner`: job `failed` with `job failed` (the exception text carries a fake path and does not reach the job), earlier document processed, failed one unprocessed; a second job processes only that one (`calls == 1`).
- A zero-question document is not sent again (`calls == 1` after two sweeps).
- `create_app()` registers the kind: with an empty database the job succeeds with zeros, no model built.

## Checks to run
- `cd backend && uv run ruff check . && uv run ruff format --check . && uv run python -m pytest -q -rs`
- `uvx pre-commit run --files <changed files>`

## Risks / Questions
- `generated`/`kept` of a document deleted mid-run count as `(generated, 0)` for the job result; harmless.
