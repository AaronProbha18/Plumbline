## 1. Dependency and settings

- [x] 1.1 `uv add psycopg-pool`. From the installed source, confirm `ConnectionPool` accepts `check=` and provides `ConnectionPool.check_connection`, and the first version with both; set the `pyproject.toml` floor to it, or to 3.2.1 if that is the first version where `connection(timeout=...)` is respected when `check` fails (the 5 s borrow bound relies on it). Read the licence from the package metadata. Record both, with how each was confirmed, in `verification.md`. Stop and re-plan if either fails.
- [x] 1.2 `core/settings.py`: `db_pool_min` (1) and `db_pool_max` (5) from `PLUMBLINE_DB_POOL_MIN` / `PLUMBLINE_DB_POOL_MAX`; `from_env` fails fast unless `1 <= min <= max`. Tests for the defaults and each rejection.

## 2. Pool

- [x] 2.1 `infra/db.py` `make_pool`; `create_app()` lifespan (`open(wait=False)`, `app.state.pool`, close on shutdown); `get_conn(request)` borrows with `timeout=5`. Full suite and the OpenAPI fixture pass; the only existing test changed is `test_invalid_request_422`, which overrides `get_recorder` (a validation test must not need the database).
- [x] 2.2 New tests from `design.md`: reuse (five sequential requests, one pid, `min=max=1`), concurrency (`pg_sleep(0.2)`, two overlapping requests both succeed), shutdown (pool closed), Postgres unavailable (500 within about 6 s). Each uses its own `create_app()` with a test-only route and `with TestClient(app)`.

## 3. Docs

- [x] 3.1 `docs/architecture/overview.md`: the two settings in the settings table (line 348 area) and the pool in the request flow, stating the pool is per process (N workers, up to N x `db_pool_max` connections). ADR 0005: `infra/db.py` is the layer's first file; `plumbline/db.py` converges with it later. `docs/guides/backend-development-guide.md`: where `get_conn` is described.
