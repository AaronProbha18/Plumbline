Issue: #89

Depends on: #88 (PR #105, `core-package`). Start after it merges; rebase first. Follows ADR 0005, migration step 2.

## Why

Each route maps errors to status codes in its own `try`/`except`, so status codes can drift between routes and every new error edits a route.

## What Changes

- New `backend/src/plumbline/api/errors.py` registers exception handlers on the app from one table: `InvalidInput` → 422, `Conflict` → 409, `Unsupported` → 415, `NotFound` → 404, `ParseError` → 422. Body: `{"detail": str(exc)}`, the shape `HTTPException` produces.
- `DuplicateName` gets the default message "A collection with this name exists", so its body is unchanged.
- Routes drop the `try`/`except` blocks that turn these errors into `HTTPException`.
- Unchanged: the `if not found: raise HTTPException(404, ...)` checks (they catch nothing), the samples loop's per-file skip, and the catch-all handlers in `/chat` and recheck.
- Docs: the backend guide's error-handling note and the architecture overview point at `api/errors.py`.

## Non-Goals

- New error classes or status codes; converting the 404 checks to `NotFound`.
- Splitting the routes (next issue).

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
| Public API or stream contract | No | Status codes and bodies must be identical; a test per error class proves it. |
| Persistence / migration | No | |
| New external dependency or service | No | |

## Impact

New `backend/src/plumbline/api/errors.py`; `backend/src/plumbline/api/app.py`; `backend/src/plumbline/collections.py` (default message); backend tests; `docs/guides/backend-development-guide.md`, `docs/architecture/overview.md`.
