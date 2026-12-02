## Checks Run

| Command | Result |
| --- | --- |
| `uv run ruff check . && uv run ruff format --check .` (backend/) | pass; 102 files formatted |
| `uv run python -m pytest -q -rs` (backend/, Postgres up) | 386 passed, 1 skipped (Ollama-only `test_models.py:66`) |
| `openspec validate split-app` | valid |
| `mkdocs build --strict` | NOT RUN: mkdocs not installed locally; pending CI. Link-check tests pass in pytest |
| frontend lint/build/test | not run: no frontend files touched |
| drift check | N/A: no `db-change` label, no Alembic revision |

## Scenario Coverage

The change has no delta specs (no `specs/` directory), so there are no scenarios.
Behaviour preservation is covered by `tests/test_openapi_contract.py` (whole OpenAPI
document vs `tests/fixtures/openapi.json`, passed after every task) and by
`tests/test_boundaries.py` (routes follow ADR 0005, `LEGACY_ROUTE_IMPORTS` rules,
`api/app.py` defines no route handler).

## Eval Results

N/A per eval-plan.

## Deviations

- `system` allowlist owner settled as #102 (the design's default); OPEN QUESTION replaced.
- Added `abstain_threshold()` to `api/deps.py` (shared by `chat` and `unanswered`).
- `Path(__file__).parents[3]` defaults became `parents[4]` in `quality` and `documents/index_samples`.
- `CONFIG_READERS` in `tests/test_boundaries.py` extended for `api/deps.py` and the `system`, `quality` and `documents` routes.
- `api/app.py` check allows the `spa` UI fallback.
- Also updated the layout block in `AGENTS.md`, which the design does not list.
- Review fixes (task 2.5): the error-map test now scans the routes files (shown failing once with a deliberate bad case, then removed); request models moved to `schemas.py`. Ruff and the full suite re-run: 386 passed, 1 skipped.

## Verdict

PASS (mkdocs strict build pending CI)
