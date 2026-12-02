## 1. Prerequisite

- [x] 1.1 Confirm #90 (PR #107) is merged and rebase on `main`. Re-grep `os.environ` / `os.getenv` and update the variable list in `design.md` if anything changed.

## 2. Settings

- [x] 2.1 `core/settings.py`: `Settings` and `from_env(environ=os.environ)` with today's names and defaults, `database_url` `repr=False`, the legacy check with identical text, and invalid-value errors naming only the variable. `config.py` re-exports. Tests: one per default, the legacy text, a non-numeric threshold, `repr` without a planted dummy password.

- [x] 2.2 Drop the legacy prefix: remove `LEGACY_PREFIX`, `LegacyConfigError`, `check_legacy_env` and `config.py`, the calls in `from_env`, `migrations/env.py` and `evals/runner.py`, the legacy tests (`test_config.py`, `test_settings.py`, `test_migrations.py`) and the legacy rows in the docs; update `test_old_names` and the `INSIGHT_RAG_*` ids in `test_models.py` as needed. Full suite and `mkdocs build --strict` pass.

## 3. Callers

- [x] 3.1 Eval runner: build `Settings` once and pass it down; require the three model variables at start; hand the throwaway URL to Alembic via `Config.attributes`; `migrations/env.py` reads the attribute or `Settings`. Check nothing the runner calls still reads `DATABASE_URL` directly. Migration and runner tests pass.
- [x] 3.2 API: `get_settings()` in `api/deps.py` (per request, `ponytail:` comment), `create_app()` builds `Settings` once to fail fast on invalid values, and `db`, `models`, `model_status` and the routers take values from settings. `_chat_model` / `_embeddings` caching unchanged. Full suite passes with import-only test changes.

## 4. Boundary and docs

- [x] 4.1 `test_boundaries.py`: only `core/settings.py` uses `os.environ` / `os.getenv`; remove `CONFIG_READERS`. Show it fails on a deliberate read elsewhere, then remove it.
- [x] 4.2 `docs/architecture/overview.md` and the backend guide: `core/settings.py` is the only environment reader; list the variables and what fails when.
