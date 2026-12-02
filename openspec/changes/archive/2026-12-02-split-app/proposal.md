Issue: #90

Depends on: #89 (PR #106, `error-map`). Start after it merges; rebase first. Follows ADR 0005, migration step 3.

## Why

`api/app.py` holds all 24 routes, the dependency providers, the `Recorder` class and the SSE helpers, so every feature edits one file.

## What Changes

- `api/app.py` becomes `create_app()`: build the app, include one `APIRouter` per feature, register the `api/errors.py` handlers, serve the UI. It keeps `app = create_app()` at module level, so `plumbline.api.app:app` still works for uvicorn and Docker.
- Dependency providers (`get_conn`, `get_embeddings`, `get_llm`, `get_retriever`, `get_recorder`, `get_connectors`, `get_scoper` and the model caches) move to `api/deps.py`. `Recorder` moves there too, as a temporary home, with a `ponytail:` comment pointing at #98 (chat feature package).
- Eight routers in `features/<name>/routes.py`, each calling today's modules: `system` (`/health`, `/models/chat/status`), `quality` (`/quality`, `/connectors`), `documents`, `chat` (with the SSE helpers), `conversations`, `collections`, `unanswered`, `feedback`. Handler function names are unchanged.
- `test_boundaries.py`: routes files follow ADR 0005 except for an explicit allowlist. Each entry names the exact import and the issue that removes it; the test fails if an allowlisted import is no longer used, and every entry must carry an issue number.
- An OpenAPI fixture taken from `main` before the split; a test compares paths, methods, parameters, request bodies, success and error responses (including those registered by #89) and response models, ignoring path order.
- Tests import providers and `Recorder` from `api.deps`.
- Docs: architecture overview (`create_app`, `deps.py`, `features/*/routes.py`) and the backend guide's "add a route" steps.

## Non-Goals

- Moving logic out of today's modules (feature issues #92 to #98).
- Settings (#91).

## Capabilities

### New

- none

### Modified

- none (behaviour-preserving refactor; archived with `--skip-specs`)

## Risk

| Area | Yes/No | Note |
| --- | --- | --- |
| Answer quality (retrieval, ranking, chunking, embeddings, prompts, graph) | No | |
| Connector / ingestion | No | |
| Auth / document ACLs | No | |
| Public API or stream contract | No | Must be identical; the OpenAPI fixture and the existing API tests prove it. |
| Persistence / migration | No | |
| New external dependency or service | No | |

## Impact

`backend/src/plumbline/api/{app,deps}.py`, new `backend/src/plumbline/features/{system,quality,documents,chat,conversations,collections,unanswered,feedback}/{__init__,routes}.py`; backend tests (import paths, `test_boundaries.py`, a new OpenAPI test and fixture); `docs/architecture/overview.md`, the backend guide.
