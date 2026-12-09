Issue: #182

Depends on #102 (merged), which left a named allowlist of three package-root modules and a `#102` legacy import entry for this issue to remove.

## Why

`models.py`, `db.py` and `model_status.py` sit at the `plumbline` package root, outside every ADR 0005 layer, so the layer rules carry an allowlist and a legacy entry for them.

## What Changes

- `models.py` (model factories) → `infra/models.py`, which ADR 0005 already lists as holding "model factories". Importers: `api/deps.py`, `evals/runner.py`, `scripts/retrieval_parity.py`, `tests/test_models.py`, `tests/test_closed_sets.py`.
- `model_status.py` → `infra/model_status.py`. A route may not import `infra`, so `api/deps.py` gains `get_chat_status`, which calls `model_status.chat_status(...)` **through the module attribute at request time** (never `from … import chat_status`), commented so that `test_response_bytes.py`'s spy and patches keep reaching it. `features/system/routes.py` takes it via `Depends`. The `#102` legacy entry goes. `test_closed_sets.py` stops deriving the `features/` path from `model_status.__file__`.
- `db.py` is removed; `tests/conftest.py` reads `Settings.from_env().database_url`.
- `test_boundaries.py`: `ROOT_FILES` is replaced by two rules: (1) the only `.py` file at the package root is `__init__.py` (no `__main__.py` or `py.typed` exists); (2) the root's directories, ignoring `__pycache__`, equal an explicit set: the layers (`core`, `ingest`, `answering`, `features`, `api`, `infra`) plus `evals` and `connectors`, each with a one-line comment citing ADR 0005.
- `test_boundaries_evidence.py`: the `stray-root-file` case now targets rule (1) and must fail naming the stray file; a new `stray-root-package` case adds a directory (e.g. `utils/`) and must fail naming it.
- Docs: `docs/architecture/overview.md` (the model-status row and the migration note), the backend guide §6 (`models.py`) and §7.4 (`db.database_url()`); ADR 0005 gets a dated amendment line (the root modules moved into `infra`, #182), with the original sentence kept.

## Confirmed Low-Risk

Moves only: same model factories, same settings, same status logic and messages. No API, persistence, retrieval or prompt change. Every commit keeps the OpenAPI, response-bytes, boundary and evidence tests green; no shims. Answer quality: No.

## Impact

- `backend/src/plumbline/{models,db,model_status}.py` (moved or removed), `infra/`, `api/deps.py`, `features/system/routes.py`, `evals/runner.py`, `scripts/retrieval_parity.py`
- `backend/tests/` (conftest, test_models, test_model_status*, test_closed_sets, test_response_bytes, test_boundaries, test_boundaries_evidence)
- `docs/architecture/overview.md`, `docs/guides/backend-development-guide.md`, `docs/adr/0005-backend-feature-packages.md`
