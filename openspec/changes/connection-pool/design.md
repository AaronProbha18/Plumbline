## Context

`api/deps.get_conn(settings)` yields `psycopg.connect(settings.database_url, autocommit=True, connect_timeout=5)` per request. `create_app()` has no lifespan; `infra/` does not exist. Every API test that touches the database overrides `get_conn` and builds `TestClient(app)` without `with`, so the lifespan never runs in the existing suite. One exception: `tests/test_chat_api.py::test_invalid_request_422` overrides `get_retriever`, `get_scoper` and `get_llm` but not `get_recorder`, so FastAPI resolves `get_recorder` -> `get_conn` before returning the 422 and the test silently opens a real connection. Production runs `fastapi run src/plumbline/api/app.py`, which runs the lifespan.

## Decisions

### Task 1.1 checks come first (triage decisions 4, 7)

- With `psycopg-pool` installed, read the installed source: confirm `ConnectionPool.__init__` accepts `check` and that `ConnectionPool.check_connection` exists, and find the first version that has both (changelog or source history). Set the `pyproject.toml` floor to that version.
- Read the package licence from its installed metadata (`importlib.metadata.metadata("psycopg-pool")`, `License` / classifiers).
- Record both, with how each was confirmed, in `verification.md`. If either check fails, stop and re-plan before writing code that depends on it.

### Pool in `infra/db.py` (triage decision 1)

```python
def make_pool(settings: Settings) -> ConnectionPool:
    return ConnectionPool(
        settings.database_url,
        min_size=settings.db_pool_min,
        max_size=settings.db_pool_max,
        kwargs={"autocommit": True, "connect_timeout": 5},
        check=ConnectionPool.check_connection,
        open=False,
    )
```

- `create_app()` gains a lifespan: `pool = make_pool(settings)`, `pool.open(wait=False)`, `app.state.pool = pool`, `try: yield`, `finally: pool.close()`. `open(wait=False)` keeps "the app starts while Postgres is down".
- `api/app.py` is a composition root, so it may import `infra` (ADR 0005). Nothing is opened at import time, so `app = create_app()` and the existing tests are unaffected.

### `get_conn` borrows (triage decisions 2, 3)

```python
def get_conn(request: Request) -> Iterator[psycopg.Connection]:
    with request.app.state.pool.connection(timeout=5) as conn:
        yield conn
```

- Postgres unavailable: the borrow waits at most 5 s (today's connect timeout) and raises `PoolTimeout`, an unhandled 500, as today's `OperationalError` is.

### Settings (triage decision 5)

- `db_pool_min: int = 1`, `db_pool_max: int = 5`, read from `PLUMBLINE_DB_POOL_MIN` / `PLUMBLINE_DB_POOL_MAX` in `from_env`, which raises the existing settings error unless both are integers and `1 <= min <= max`.
- Docs say the pool is per process: N workers means up to N x `db_pool_max` Postgres connections.

### Unchanged (triage decisions 6, 9)

- The eval runner keeps its own connection. `plumbline/db.py` stays; ADR 0005 notes it converges with `infra/db.py` later (#99/#102).

### Tests (triage decision 8)

Each test builds its own app with `create_app()` and `DATABASE_URL` / pool settings set by `monkeypatch`, adds a **test-only** route on that instance that depends on the real `get_conn`, and uses `with TestClient(app)` so the lifespan runs. The production app gets no new route.

- **Reuse**: `db_pool_min=1`, `db_pool_max=1`; a route returns `SELECT pg_backend_pid()`; five sequential requests all return the same pid. (On today's code each request opens its own connection, so the pids differ and the test fails.)
- **Concurrency**: `db_pool_max=1`; a route runs `SELECT pg_sleep(0.2)` then returns; two requests sent from two threads at once both return 200, and the second waited for the first's connection (elapsed time at least about 0.4 s in total).
- **Shutdown**: after the `with` block exits, `app.state.pool.closed` is true.
- **Unavailable**: `DATABASE_URL` points at a closed local port; a request through `get_conn` returns 500 within about 6 s.
- **Settings**: `from_env` rejects `min=0`, `min > max` and non-integers; the defaults are 1 and 5.
- One existing test changes: `test_invalid_request_422` also overrides `get_recorder`, because a validation test must not need the database. No other existing test changes.

## Interfaces

```python
# infra/db.py
def make_pool(settings: Settings) -> ConnectionPool: ...
# api/deps.py
def get_conn(request: Request) -> Iterator[psycopg.Connection]: ...
# core/settings.py
db_pool_min: int = 1
db_pool_max: int = 5
```

## Data

none

## Risks / Open Questions

- `check=` / `check_connection` and the licence are unverified until task 1.1.
