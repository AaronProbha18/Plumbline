## Checks Run

Run from `backend/` unless noted, on branch `refactor/88-core-package` at `9debb14`, in this session.

| Command | Result |
| --- | --- |
| `uv run ruff check .` | All checks passed |
| `uv run ruff format --check .` | 82 files already formatted |
| `docker compose up -d db` | plumbline-db-1 (pgvector pg18) healthy |
| `uv run python -m pytest -q -rf` (with Postgres) | 372 passed, 1 skipped (56s). The skip is `tests/test_models.py:66`, which needs Ollama |
| Earlier run without Postgres (Docker was down) | 3 failed (`test_chat_api.py::test_invalid_request_422[*]`, connection timeout), 188 skipped. Same 3 failures on a clean `origin/main` worktree, so environmental. Superseded by the run above |
| `openspec validate core-package` (repo root) | Change 'core-package' is valid |
| Drift check | Not run: no `db-change` label and no Alembic revision added |

The DB-backed tests (ingestion, migrations, API) ran in the full pytest run above.

Not run: the Ollama-dependent test (1 skipped), `mkdocs build --strict` (mkdocs not installed). `test_check_links.py` is part of the pytest run above.

## Scenario Coverage

No spec deltas (behaviour-preserving refactor), so there are no `#### Scenario:` entries. Task-level behaviours instead:

| Behaviour | Test |
| --- | --- |
| Each request error is a subclass of its new base; the `ValueError` ones still are `ValueError` | `tests/test_core_errors.py` |
| `core/` imports no `psycopg`, `fastapi`, `httpx` or other `plumbline` package; test fails on a bad import | `tests/test_boundaries.py::test_core_imports_no_io_or_other_plumbline_package` (failure shown for `import psycopg` and `from plumbline.db import ...` during task 2.3; the sub-agent's report, not re-run here) |
| `new_public_id` moved unchanged; no caller breaks | existing suite, 372 passed with Postgres |
| No status-code or body change | existing API tests, passing with Postgres |

## Eval Results

N/A per eval-plan.

## Deviations

- Migration `0004` keeps its local copy of `new_public_id` instead of importing `plumbline.core.ids` (decision A, approved by the user). `proposal.md`, `design.md` and `tasks.md` were corrected to match.
- `ingestion.py` imports `new_public_id` from `plumbline.core.ids` (a plain import, no re-export). Recorded in `proposal.md` and `design.md`.

## Verdict

PASS. Ruff, format, the full pytest suite with Postgres (372 passed, 1 Ollama-only skip) and `openspec validate` all pass.
