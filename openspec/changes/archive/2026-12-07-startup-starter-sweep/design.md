## Known limit: worst-case startup wait

Startup waits at most `STARTUP_DB_WAIT` (1 s) for the check's connection. `runner.submit` then opens its own connection with the job runner's `_WAIT` (5 s). Worst case, about 6 s, and only when the database is up but stalls between the two calls. The aim was to keep the pool's 30 s default out of startup, and it is.

Accepted: bounding `submit` would change the job runner's interface for an unlikely corner.

## Migrations run outside the app

No code path in the running app runs Alembic: the Docker image runs `alembic upgrade head` as a separate command before `fastapi run`, and only `evals/runner.py` (the `plumbline-eval` CLI) and the tests call it in-process. Alembic's `fileConfig` replacing the root log handlers therefore only affects the tests (hence the `app_logs` fixture), not production logging.
