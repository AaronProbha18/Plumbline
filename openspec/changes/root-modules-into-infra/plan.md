## Task
1.1 Move `models.py` to `infra/models.py`; update `api/deps.py`, `evals/runner.py`, `scripts/retrieval_parity.py`, `tests/test_models.py`, `tests/test_closed_sets.py`; drop `models.py` from `ROOT_FILES`. Test: suite; ruff on `backend/` and `scripts/`.

## Scope
- `git mv` `models.py` into `infra/`; importers use `from plumbline.infra import models` so every `models.x` use and patch target stays textually the same.
- `model_status.py` (still at the root until 2.1) imports `models` the same way, so it keeps working.
- Guides read: backend development guide, architecture overview, ADR 0005.
## Not in scope
- `model_status.py` and `db.py` moves, the root rules, docs (2.1, 3.1).

## Files
| File | Change |
| --- | --- |
| `backend/src/plumbline/models.py` -> `infra/models.py` | move, content unchanged |
| `api/deps.py`, `evals/runner.py`, `scripts/retrieval_parity.py` | import `models` from `plumbline.infra` |
| `model_status.py` | same import change (orphaned by the move) |
| `tests/test_models.py`, `tests/test_closed_sets.py`, `tests/test_model_status.py` | same import change |
| `tests/test_boundaries.py` | drop `models.py` from `ROOT_FILES` |

## Tests
- Existing suite (`test_models.py` covers the factories; boundaries tests cover infra/composition-root imports).

## Checks to run
- `uv run ruff check . && uv run ruff format --check .` in `backend/` and on `scripts/`
- `uv run python -m pytest` (db up, `--extra ollama`)
- `uvx pre-commit run --files <changed>`

## Risks / Questions
- `model_status.py` stays at the root until 2.1 and now imports infra, which `test_only_composition_roots_import_infra` forbids. Smallest fix: list it in `COMPOSITION_ROOTS` with a comment, removed in 2.1. Add to Files: `tests/test_boundaries.py` (also).
