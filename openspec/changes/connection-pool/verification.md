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
