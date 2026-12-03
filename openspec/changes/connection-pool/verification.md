# Verification: connection-pool

## Task 1.1 findings

| Check | Result | How confirmed |
| --- | --- | --- |
| Installed version | `psycopg-pool` 3.3.3 (with `psycopg` 3.3.9) | `uv add psycopg-pool`; `importlib.metadata.version` |
| `ConnectionPool` accepts `check=` | Yes | `inspect.signature(ConnectionPool.__init__)` shows `check: ConnectionCB \| None = None` |
| `ConnectionPool.check_connection` exists | Yes, a `@staticmethod` taking a connection | `psycopg_pool/pool.py` in the installed package (`def check_connection(conn)`); the pool calls it on `check=` |
| First version with both | 3.2.0 | Upstream `docs/news_pool.rst`: "psycopg_pool 3.2.0: Add `check` parameter to the pool constructor and `ConnectionPool.check_connection()` method"; `docs/api/pool.rst`: `versionchanged:: 3.2` (`check`), `versionadded:: 3.2` (`check_connection`). The installed wheel carries no changelog, so this part is from upstream docs, not the installed source. |
| Floor set | `psycopg-pool>=3.2.1` in `backend/pyproject.toml` | Decision: floor raised from 3.2.0 because 3.2.1 fixes `connection(timeout=...)` being ignored when `check` fails (upstream news: "Respect the timeout parameter on connection() when check fails"), which the 5 s borrow bound relies on. `uv.lock` pins 3.3.3, so Plumbline runs the fixed code; the floor guarantees the fix for installers using the version range. |
| Licence | LGPL-3.0-only | `License-Expression` in the installed package metadata (`psycopg-pool-3.3.3.dist-info/METADATA`). `psycopg`, already a dependency, is also LGPL-3.0-only, so this adds no new licence family. |

## Decisions

- **Existing test changed (2.1):** `test_invalid_request_422` overrides `get_recorder`. It is a validation test and previously opened a real database connection only because FastAPI resolves `get_recorder` -> `get_conn` before returning the 422. design.md and tasks.md amended first.
- **Licence:** LGPL-3.0-only accepted; same as `psycopg`, already a dependency.
- **Lifespan:** `pool.close()` in `finally`, so the pool closes even if shutdown is interrupted by an exception.

## Checks Run

| Command | Result |
| --- | --- |
| `uv run ruff check .` (backend/) | All checks passed |
| `uv run ruff format --check .` (backend/) | 129 files already formatted |
| `uv run python -m pytest -q -rs` (backend/, Postgres up), before the review cleanup | 486 passed, 1 skipped (`tests/test_models.py:67`, needs Ollama; skipped at baseline too) |
| `openspec validate connection-pool` | Change 'connection-pool' is valid |
| Old-behaviour check: `get_conn` temporarily switched to a fresh `psycopg.connect(..., autocommit=True, connect_timeout=5)`; `uv run python -m pytest tests/test_pool.py -q -x -k reuse` | FAILED as intended: `assert 5 == 1`, pids `{9810, 9813, 9814, 9815, 9816}` (five different backends) |
| `uv run python -m pytest -q` (backend/), after merging the two outage tests per review | 485 passed, 1 skipped, 0 failed |
| Revert: `git checkout backend/src/plumbline/api/deps.py`; `git status --porcelain` | Empty (clean tree) |
| `uv run python -m pytest tests/test_pool.py -q` after the revert | 5 passed |

Not run this session: frontend checks, evals, smoke script, `mkdocs build --strict`, a type checker (AGENTS.md lists none). No `db-change` label and no Alembic revision, so no drift check.

## Scenario Coverage

The change has no `specs/` directory, so there are no `#### Scenario:` entries. Coverage against the design.md Tests section:

| design.md test | Test |
| --- | --- |
| Reuse (five requests, one pid, min=max=1) | `tests/test_pool.py::test_sequential_requests_reuse_one_connection` |
| Concurrency (`pg_sleep(0.2)`, two overlapping requests) | `tests/test_pool.py` concurrency test |
| Shutdown (pool closed) | `tests/test_pool.py` shutdown test |
| Unavailable (`PoolTimeout` after the 5 s borrow timeout, which FastAPI returns as a 500) | `tests/test_pool.py::test_unavailable_postgres_times_out_after_the_borrow_timeout` (4.5 <= t < 8 s) |
| Settings (defaults, rejections) | `tests/test_settings.py` |

## Eval Results

N/A per eval-plan.

## Deviations

- One existing test changed (`test_invalid_request_422` overrides `get_recorder`); design.md and tasks.md were amended first (commit 7de40c4).
- Floor `psycopg-pool>=3.2.1` instead of 3.2.0.
- Lifespan closes the pool in `finally`.

## Verdict

PASS
