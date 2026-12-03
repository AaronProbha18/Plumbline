Issue: #100

Design: "Plumbline Backend LLD: Package Structure for Scale", migration step 7. #91 (settings) is merged.

## Why

`api/deps.get_conn` opens a new psycopg connection for every request. Setup cost and Postgres's connection limit bite under concurrent use.

## What Changes

- New dependency `psycopg-pool`. Its floor version and licence are confirmed in task 1.1 (see Risk) and recorded in `verification.md`.
- New `infra/db.py`: `make_pool(settings) -> ConnectionPool` (`min_size`, `max_size` from settings; `kwargs={"autocommit": True, "connect_timeout": 5}`; `check=ConnectionPool.check_connection`; `open=False`). It is the first file of the `infra/` layer.
- `api/app.py` `create_app()`: a lifespan that opens the pool with `open(wait=False)` (the app still starts while Postgres is down), stores it on `app.state.pool`, and closes it on shutdown. Nothing opens at import.
- `api/deps.get_conn(request)`: `with request.app.state.pool.connection(timeout=5) as conn: yield conn`. `deps.py` does not import `infra`.
- `core/settings.py`: `db_pool_min` (default 1) and `db_pool_max` (default 5) from `PLUMBLINE_DB_POOL_MIN` / `PLUMBLINE_DB_POOL_MAX`; `from_env` fails fast unless `1 <= min <= max`. This settles the issue's OPEN QUESTION with its own assumption (min 1, max 5).
- The eval runner and `plumbline/db.py` (`database_url()`) are unchanged.
- Docs: the pool is **per process** (N workers means up to N x `db_pool_max` connections); ADR 0005 notes `infra/db.py` as the layer's first file and that `plumbline/db.py` converges with it later; architecture overview (settings table, request flow); backend guide.

## Non-Goals

- Async database access; tuning beyond the defaults; pooling in the eval runner; moving `plumbline/db.py`.

## Capabilities

### New

- none

### Modified

- none (no change in behaviour or contract; archived with `--skip-specs`)

## Risk

| Area | Yes/No | Note |
| --- | --- | --- |
| Answer quality (retrieval, ranking, chunking, embeddings, prompts, graph) | No | |
| Connector / ingestion | No | |
| Auth / document ACLs | No | |
| Public API or stream contract | No | Same URLs, bodies and status codes; Postgres down is still a 500 after about 5 s. |
| Persistence / migration | Yes (narrow) | Connections are reused across requests. Autocommit and the 5 s timeout are kept; each connection is checked before it is handed out, so a Postgres restart does not fail the next request. No migration. |
| New external dependency or service | Yes | `psycopg-pool`. Task 1.1 confirms, before any code depends on them: that `ConnectionPool` accepts `check=` and provides `ConnectionPool.check_connection`, and from which version (sets the floor); and the package licence from its metadata. |

## Impact

`backend/pyproject.toml`, `uv.lock`, new `backend/src/plumbline/infra/{__init__,db}.py`, `api/app.py`, `api/deps.py`, `core/settings.py`; new backend tests (pool reuse, concurrency, shutdown, Postgres unavailable, settings validation); `docs/adr/0005-backend-feature-packages.md`, `docs/architecture/overview.md`, `docs/guides/backend-development-guide.md`.
