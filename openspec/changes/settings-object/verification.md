## Checks Run

| Command | Result |
| --- | --- |
| `uv run ruff check .` (backend/) | pass |
| `uv run ruff format --check .` (backend/) | pass: 105 files already formatted |
| `uv run python -m pytest -q` (backend/) | pass: 383 passed, 1 skipped. (`uv run pytest` fails here with a uv trampoline path error, so `python -m pytest` was used.) |
| `openspec validate settings-object` | pass: change is valid |
| `openspec validate --all` | pass: 20 passed, 0 failed |
| `mkdocs build --strict` | pass |
| Drift check | not applicable: no new Alembic revision, no `db-change` |
| Frontend lint/build/test | not run: no frontend files changed |

An earlier run failed `test_old_names` on a docs row; that was fixed in `8b0ef0a`, and the legacy check was then removed in task 2.2.

## Scenario Coverage

| Spec scenario | Test |
| --- | --- |
| product-naming, MODIFIED "Old names only where allowed": Repository search | `tests/test_old_names.py::test_old_names_only_in_allowed_places` |
| product-naming, REMOVED "Legacy env vars stop startup" | no scenario to cover; the requirement is removed |

## Eval Results

N/A per eval-plan.

## Deviations

- Scope change decided during development: the `INSIGHT_RAG_*` legacy check is dropped, so a leftover old variable is silently ignored. This changes the main spec `product-naming` (delta spec added) and the issue's scope line.
- Migration 0001 still reads `PLUMBLINE_EMBEDDING_DIM` from `os.environ`, outside the boundary test's scope; documented in `design.md` and the docs.
- `runner.run()` gained a required `settings` keyword, so `tests/test_runner.py` changed beyond import-only edits.
- `models.py` and `model_status.py` call `Settings.from_env()` themselves instead of receiving Settings.
- The 0.3 threshold default is duplicated in `core` and `graph`, with a test asserting they match.

## Verdict

PASS
