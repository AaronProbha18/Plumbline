Every commit keeps the full backend suite green, including `test_openapi_contract.py`, `test_response_bytes.py`, `test_boundaries.py` and `test_boundaries_evidence.py`. No shims: each move deletes the old module and updates every importer.

## 1. Models

- [x] 1.1 Move `models.py` to `infra/models.py`; update `api/deps.py`, `evals/runner.py`, `scripts/retrieval_parity.py`, `tests/test_models.py`, `tests/test_closed_sets.py`; drop `models.py` from `ROOT_FILES`. Test: suite; ruff on `backend/` and `scripts/`.

## 2. Model status, db and the root rules

- [x] 2.1 Move `model_status.py` to `infra/model_status.py`. Add `get_chat_status` in `api/deps.py`, calling `model_status.chat_status(...)` through the module attribute at request time, with a comment saying why; `features/system/routes.py` uses it via `Depends`. Delete the `#102` legacy entry. Fix `test_closed_sets.py`'s `features/` path and the `test_response_bytes.py` / `test_model_status*.py` imports (patch targets unchanged in kind). Remove `db.py`; `conftest.py` reads `Settings`. Replace `ROOT_FILES` with the two root rules (only `__init__.py`; directories, ignoring `__pycache__`, equal the commented ADR set). In `test_boundaries_evidence.py`, retarget `stray-root-file` to the file rule and add `stray-root-package`; each fails naming the stray. Test: suite; `GET /models/chat/status` response bytes unchanged.

## 3. Docs and verify

- [ ] 3.1 Update `docs/architecture/overview.md` (model-status row, migration note), backend guide §6 and §7.4, and add the dated ADR 0005 amendment line. `mkdocs build --strict`, `check_links.py`, typos; full suite, ruff, pre-commit; `verification.md`.
