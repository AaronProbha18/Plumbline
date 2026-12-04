## Context

On `main`, environment reads are spread across modules. Ten variables: `DATABASE_URL`, `PLUMBLINE_LLM`, `PLUMBLINE_EMBEDDINGS`, `PLUMBLINE_JUDGE_LLM`, `PLUMBLINE_MODEL_BASE_URL`, `PLUMBLINE_ABSTAIN_THRESHOLD`, `PLUMBLINE_EVAL_SUMMARY`, `PLUMBLINE_SAMPLES_DIR`, `PLUMBLINE_UI_DIR`, plus the `INSIGHT_RAG_*` legacy check in `config.py` (dropped by this change). Re-grepped after #90 merged: the list is unchanged for `src/plumbline`; the only other read is `PLUMBLINE_EMBEDDING_DIM` in `migrations/versions/0001_initial.py`, which is outside the boundary test's scope (`src/plumbline`) and stays as is. The API starts without model variables (`/health` returns `chat_model: null`); `models._env` raises a `RuntimeError` naming the variable at first use. `_chat_model` and `_embeddings` are `@cache`d, so a model is built once per process on main; after this change, once per distinct `Settings` value. The eval runner sets `os.environ["DATABASE_URL"]` so `migrations/env.py` migrates its throwaway database. Tests set variables with `monkeypatch` after `app` is imported.

## Decisions

### Frozen dataclass, no new dependency (triage decision; closes the LLD's open question)

- **Choice**: `@dataclass(frozen=True) class Settings` with `from_env(environ=os.environ)`. Tests pass a dict.
- **Alternatives**: `pydantic-settings` (rejected for now: a new dependency, and its validation errors include the input value unless configured). Revisit when #23 needs layered sources.
- **ADR**: follows ADR 0005 ("settings read once" at the composition roots).

### Never print a value

- `database_url: str = field(repr=False)`. Error messages name the variable only. Tests: `repr(Settings(...))` with a planted dummy password does not contain it; an invalid threshold's error names `PLUMBLINE_ABSTAIN_THRESHOLD` and not the value.

### What fails, and when (triage decision)

- API: model variables optional; using a model without one raises the same message as today. Invalid values fail when `Settings` is built, and `create_app()` builds it once so they fail at startup.
- Eval runner: the three model variables are required when it starts.

### Per-request settings in the API (triage decision)

- `get_settings()` returns `Settings.from_env()` per request, so tests that `monkeypatch` the environment keep working with import-only changes. `ponytail:` comment: cache when #23 adds saved settings.
- Rejected: `lru_cache` + `dependency_overrides` (every env-patching test would change).

### Model caches unchanged (triage condition)

- `_chat_model()` and `_embeddings()` stay `@cache`d and build from `Settings.from_env()` on first use. A fresh `Settings` per request does not mean a fresh model per request; changing that is #23's job.

### Eval runner and Alembic

- The runner builds `Settings` once, passes it to `db`, ingestion and models, and sets `cfg.attributes["database_url"] = url` on the Alembic `Config` instead of writing `os.environ`. `migrations/env.py` uses `context.config.attributes.get("database_url")`, else `Settings.from_env().database_url`, so `env.py` never reads the environment itself.
- Task 3.1 checks that nothing the runner calls (`db.connect`, ingestion, models) still reads `DATABASE_URL` directly, or the throwaway database would be silently bypassed.

### Legacy check

- Removed: `PLUMBLINE_` is the only prefix. No `LegacyConfigError`, `check_legacy_env` or `config.py`; the runner and `migrations/env.py` stop calling or catching them. The `connectors/registry.py` entry-point group warning is not an environment variable and is out of scope.

### Boundary rule

- `test_boundaries.py`: no module except `core/settings.py` uses `os.environ` or `os.getenv` (AST check). `CONFIG_READERS` is removed.

## Interfaces

```python
@dataclass(frozen=True)
class Settings:
    database_url: str = field(repr=False)
    llm: str | None
    embeddings: str | None
    judge_llm: str | None
    model_base_url: str | None
    abstain_threshold: float
    eval_summary: Path
    samples_dir: Path
    ui_dir: Path | None

    @classmethod
    def from_env(cls, environ: Mapping[str, str] = os.environ) -> "Settings": ...
```

Field order and defaults follow today's code exactly; task 2.1 lists them with a test per default.

## Data

none

## Risks / Open Questions

- Defaults computed from paths (`PLUMBLINE_EVAL_SUMMARY`, `PLUMBLINE_SAMPLES_DIR`) must resolve the same directories as today; covered by the per-default tests.
