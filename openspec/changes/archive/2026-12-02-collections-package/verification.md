## Checks Run

Postgres was up (`docker compose ps`: `plumbline-db-1` healthy), so DB-backed tests ran.

| Command | Result |
| --- | --- |
| `uv run ruff check .` (backend/) | All checks passed |
| `uv run ruff format --check .` (backend/) | 108 files already formatted |
| `uv run python -m pytest -q -rs` (backend/) | 401 passed, 1 skipped (`test_models.py:67` needs Ollama, unrelated) |
| `openspec validate collections-package` | valid |
| `mkdocs build --strict` | built, no warnings |

`uv run pytest` fails here with "uv trampoline failed to canonicalize script path" (local Windows launcher problem); `python -m pytest` runs the same suite. Frontend checks not run: no frontend files touched. Drift check: not applicable, no `db-change` label and no Alembic revision.

## Scenario Coverage

| Spec scenario | Test |
| --- | --- |
| N/A: this change has no delta specs (behaviour-preserving refactor). Behaviour is held by the existing collections/documents/chat API tests, the unchanged OpenAPI fixture, and the new `test_collections_repo.py`, `test_collections_service.py` and `test_boundaries.py` tests. | |

## Eval Results

N/A per eval-plan.

## Deviations

- Allowlist edits in `test_boundaries.py` (drop #92 entry, rename documents entry) landed in task 3.1 rather than 3.2, because deleting `plumbline/collections.py` makes the stale-entry test fail otherwise.
- `_internal_imports` in `test_boundaries.py` now records `plumbline.features.<x>.y` for `from plumbline.features.<x> import y`.
- Documents routes use `import plumbline.features.collections.service as collections_service`; the design did not specify the import style.
- `service.py` imports `psycopg` for type hints only; the new service rules do not forbid it.
- Still to do: link #109 from the PR description (done in rag-pr).

## Verdict

PASS
