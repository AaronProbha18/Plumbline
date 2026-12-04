Issue: #91

Depends on: #90 (PR #107, `split-app`). Start after it merges; rebase first. Follows ADR 0005, migration step 4.

## Why

Ten environment variables are read across `api/app.py`, `models.py`, `model_status.py`, `db.py`, `config.py` and `evals/runner.py`, so there is no single place for the effective settings that saved settings (#23) will need.

## What Changes

- `core/settings.py`: a frozen dataclass `Settings` with `Settings.from_env(environ: Mapping[str, str] = os.environ)`, the only reader of the environment. Same variable names, defaults and meanings. `database_url` is `field(repr=False)`.
- The `INSIGHT_RAG_*` legacy check is dropped (decided in #91): `PLUMBLINE_` is the only prefix. `LegacyConfigError`, `check_legacy_env` and `config.py` are removed, with their tests and docs rows. A leftover `INSIGHT_RAG_*` variable is now silently ignored; this is the one behaviour change in this refactor.
- Invalid values (for example a non-numeric `PLUMBLINE_ABSTAIN_THRESHOLD`) raise an error naming the variable, never its value. Optional model variables stay optional for the API and fail at first use naming the variable, as today. The eval runner requires `PLUMBLINE_LLM`, `PLUMBLINE_EMBEDDINGS` and `PLUMBLINE_JUDGE_LLM` when it starts.
- API: `create_app()` calls `Settings.from_env()` once so invalid values fail at startup; `api/deps.get_settings()` builds a fresh `Settings` per request (`ponytail:` per-request read; cache when #23 adds saved settings). Routes and providers take settings from it.
- Model caching keeps one model per distinct `Settings` value, built at first use; nothing changes variables at runtime today.
- Eval runner: builds `Settings` once and passes it down; it stops writing `os.environ["DATABASE_URL"]` and hands the throwaway database URL to Alembic through `Config.attributes`. `migrations/env.py` reads that attribute, else `Settings.from_env().database_url`.
- `test_boundaries.py`: only `core/settings.py` may use `os.environ` or `os.getenv`; `CONFIG_READERS` is replaced by that rule.
- Docs: the architecture overview and backend guide name `core/settings.py` as the only environment reader and list the variables.

## Non-Goals

- Saved settings or presets (#23); renaming any variable; changing how models are cached.

## Capabilities

### New

- none

### Modified

- `product-naming`: removes "Legacy env vars stop startup"; "Old names only where allowed" no longer lists the legacy env check.

## Risk

| Area | Yes/No | Note |
| --- | --- | --- |
| Answer quality (retrieval, ranking, chunking, embeddings, prompts, graph) | No | Model ids and threshold are read with identical values and defaults. |
| Connector / ingestion | No | |
| Auth / document ACLs | No | `database_url` carries credentials; excluded from `repr` and error messages. |
| Public API or stream contract | No | |
| Persistence / migration | No | `migrations/env.py` gets the URL from `Settings` or the Alembic config attribute; the SQL is unchanged. |
| New external dependency or service | No | Dataclass, no `pydantic-settings`. |

## Impact

New `backend/src/plumbline/core/settings.py`; `backend/src/plumbline/{config,db,models,model_status}.py`, `api/{app,deps}.py`, the feature routers that read settings, `evals/runner.py`, `backend/migrations/env.py`; backend tests (`test_boundaries.py`, a new `test_settings.py`, import paths); `docs/architecture/overview.md`, the backend guide.
