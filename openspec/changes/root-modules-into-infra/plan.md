## Task
2.1 Move `model_status.py` to `infra/model_status.py`. Add `get_chat_status` in `api/deps.py`, calling `model_status.chat_status(...)` through the module attribute at request time, with a comment saying why; `features/system/routes.py` uses it via `Depends`. Delete the `#102` legacy entry. Fix `test_closed_sets.py`'s `features/` path and the `test_response_bytes.py` / `test_model_status*.py` imports (patch targets unchanged in kind). Remove `db.py`; `conftest.py` reads `Settings`. Replace `ROOT_FILES` with the two root rules (only `__init__.py`; directories, ignoring `__pycache__`, equal the commented ADR set). In `test_boundaries_evidence.py`, retarget `stray-root-file` to the file rule and add `stray-root-package`; each fails naming the stray. Test: suite; `GET /models/chat/status` response bytes unchanged.

## Scope
- `git mv model_status.py infra/`; importers use `from plumbline.infra import model_status`, so `model_status.x` references and patch targets stay textually the same.
- `api/deps.py`: `get_chat_status(settings, refresh=False)` plus a `ChatStatus` alias (like `Cfg`, `Conn`, `Runner`); the route takes `ChatStatus`. `refresh` stays a query parameter of the same name, type and default, so the OpenAPI document does not change.
- `conftest.py` reads `Settings.from_env().database_url`; `db.py` is deleted (its only importer).
- `test_boundaries.py`: `LEGACY_ROUTE_IMPORTS` becomes `{}`; the temporary `model_status.py` entry in `COMPOSITION_ROOTS` (added in 1.1) is removed; `ROOT_FILES` and its test are replaced by `ROOT_PACKAGES` and two tests.
- Evidence: the three `route-entry-*` cases relied on the real `#102` entry; `route-entry-stale` and `route-entry-without-issue` get a patched synthetic entry (as the service cases do), `route-entry-removed` has nothing left to prove and goes. `stray-root-file` targets the file rule; new `stray-root-package` creates `utils/__init__.py`, so `_edited` creates and removes the parent directory.
- Guides read: backend development guide, architecture overview, ADR 0005.
## Not in scope
- Docs and the ADR amendment (3.1); `infra/db.py` (pool) unchanged.

## Files
| File | Change |
| --- | --- |
| `src/plumbline/model_status.py` -> `infra/model_status.py` | move, unchanged |
| `src/plumbline/db.py` | deleted |
| `api/deps.py` | `get_chat_status`, `ChatStatus` |
| `features/system/routes.py` | `ChatStatus` instead of `model_status` |
| `tests/conftest.py` | `Settings` instead of `db` |
| `tests/test_closed_sets.py`, `test_model_status.py`, `test_model_status_api.py`, `test_response_bytes.py` | import `model_status` from infra; closed-sets `FEATURES` path from the package |
| `tests/test_boundaries.py`, `test_boundaries_evidence.py` | as in Scope |

## Tests
- `test_response_bytes.py::test_model_status` (spy on `model_status.chat_status`, body bytes) and `test_openapi_contract.py` prove the route is unchanged; the boundary and evidence tests prove the two root rules and that each fails naming the stray.

## Checks to run
- ruff check and format on `backend/` and `scripts/`; full `uv run python -m pytest` (db up, `--extra ollama`); `uvx pre-commit run --files <changed>`

## Risks / Questions
- A route Depends is resolved per request, and `get_chat_status` looks `model_status.chat_status` up on the module each call, so spies and monkeypatches keep working (checked by the existing test).
