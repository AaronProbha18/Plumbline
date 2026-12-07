Issue: #158

## Why

`Settings.from_env` reads variables that have a default with `environ.get(name, default)`, so an empty value (as `.env.example` ships for `PLUMBLINE_EVAL_SUMMARY`) wins over the default. `PLUMBLINE_EVAL_SUMMARY` and `PLUMBLINE_SAMPLES_DIR` become the current directory, `DATABASE_URL` becomes `""`, and an empty threshold or pool size stops startup. Only the model variables and `PLUMBLINE_UI_DIR` treat empty as unset today.

## What Changes

- **One helper** in `core/settings.py`, e.g. `_get(environ, name, default)`: a value that is empty after `.strip()` counts as unset and gives `default`; any other value is returned as given. Every variable with a default goes through it: `PLUMBLINE_EVAL_SUMMARY`, `PLUMBLINE_SAMPLES_DIR`, `DATABASE_URL`, `PLUMBLINE_ABSTAIN_THRESHOLD`, and `PLUMBLINE_DB_POOL_MIN`/`MAX` (inside `_pool_size`). The model settings and `PLUMBLINE_UI_DIR`, which already treat empty as unset with their own code, go through it too with `None` as the default, so every setting follows one rule (a whitespace-only model setting now also counts as unset). Invalid non-empty values keep their existing errors.
- **`.env.example`**: `PLUMBLINE_EVAL_SUMMARY` becomes a commented-out line, showing it as optional.
- **Compose precedence, checked**: `docker compose config` with an empty `PLUMBLINE_EVAL_SUMMARY=` in `.env` and the docs' `docker-compose.override.yml` resolves to the override's path; recorded in `verification.md`.

## Confirmed Low-Risk

Settings parsing only: a value that used to break startup or point at the current directory now takes the documented default. No API, persistence, retrieval, prompt or model change. Answer quality: No. No settings spec exists, so no spec delta.

## Impact

- `backend/src/plumbline/core/settings.py`, `backend/tests/test_settings.py`
- `.env.example`
