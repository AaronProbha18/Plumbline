## Checks Run

Run in this session, in `d:\PROJECTS\plumbline-156`, Postgres up via `docker compose up -d db` (healthy).

| Command | Result |
| --- | --- |
| `uv sync --locked --extra ollama` (backend/) | installed `langchain-ollama` 1.1.0 and `ollama` 0.6.3 |
| `uv run ruff check .` | All checks passed |
| `uv run ruff format --check .` | 156 files already formatted |
| `uv run python -m pytest -q -rs` | **771 passed, 1 skipped, 0 failed** (3 min 49 s) |
| `mkdocs build --strict` | built, no warnings about links or pages |
| `openspec validate --all` | 25 passed, 0 failed (includes `change/startup-starter-sweep`) |
| `python scripts/check_links.py` | links ok (404 files) |

- The skip is `test_models.py:67`, which needs a running Ollama (`-m llm`). It is not part of this change.
- The earlier `test_models.py` ImportError was the missing `ollama` extra; with the extra installed it is gone.
- Not run: frontend checks (no frontend file changed), `plumbline-eval` and the drift check (no `answer-quality-change` or `db-change` label, no Alembic revision).

### Scenario coverage

| Scenario | Test |
| --- | --- |
| Unprocessed documents at startup | `test_job_lifespan.py::test_startup_queues_one_sweep_for_unprocessed_documents` |
| Nothing to process | `test_startup_queues_nothing_when_every_document_is_processed` |
| Sweep interrupted by a restart | `test_startup_replaces_an_interrupted_sweep` |
| Recovery failed | `test_startup_skips_the_check_after_a_failed_recovery` |
| Slow connection | `test_startup_survives_a_timed_out_check_connection` |
| Submit fails | `test_startup_logs_a_failing_submit_and_still_starts` |
| (existing) Postgres down | `test_startup_survives_postgres_being_down` still passes |
| `has_unprocessed` (task 1.1) | `test_starter_questions_sweep.py::test_has_unprocessed_*` (4 tests: no documents, unprocessed, all processed, failed attempts only) |

## Confirms

- The sweep is submitted once at startup only when a document is unprocessed, after a successful recovery, with the check's connection bounded by the shared `STARTUP_DB_WAIT` (1 s).
- The app never runs migrations in-process: the Dockerfile `CMD` runs `alembic upgrade head` as a separate command before `fastapi run`, and only the `plumbline-eval` CLI (`evals/runner.py`) and the tests call Alembic in-process. Alembic's `fileConfig` replacing the log handlers therefore affects only the tests (hence the `app_logs` fixture), not production logging.

## Deviation

None from the proposal. Accepted limit, recorded in `design.md`: worst case about 6 s at startup (1 s for the check's connection plus `submit`'s own 5 s wait), only when the database is up but stalls between the two calls. The pool's 30 s default stays out of startup.

## Verdict

PASS
