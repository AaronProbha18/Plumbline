## Context

On `main`, `api/app.py` defines `app = FastAPI(...)` at module level, 24 routes, the dependency providers, `Recorder` and the SSE helpers. Ten test files import `app` and `get_*` (and `Recorder`) from `plumbline.api.app` and override providers via `app.dependency_overrides`. ADR 0005 puts routers in `features/<name>/routes.py`, which may import only `fastapi`, their own `service` and `schemas`, and `api.deps`. Feature issues #92 to #98 create those services later.

## Decisions

### Routers in `features/<name>/routes.py` now (triage decision, option b)

- **Choice**: Create each router where it will finally live, calling today's flat modules.
- **Alternatives**: `api/routes/<feature>.py` (rejected: every file would move twice).
- **Why**: Each route file moves once.
- **ADR**: follows ADR 0005, with the temporary exception below.

### Allowlist for the temporary exception (triage conditions)

- **Choice**: In `test_boundaries.py`, a dict `LEGACY_ROUTE_IMPORTS = {"features/documents/routes.py": {("plumbline.ingestion", "#96"), ...}}`. The test:
  1. fails if a routes file imports anything not allowed by ADR 0005 and not in its allowlist;
  2. fails if an allowlisted import is no longer present in that file (stale entry);
  3. fails if an entry's issue reference is not `#<number>`.
- **Owners**: documents #96, chat #98, conversations #93, collections #92, unanswered #94, feedback #95, quality #97.
- `system` (`/health`, `/models/chat/status`) has no feature issue; its imports (`plumbline.model_status`) are owned by #102 (enforce the full layer rules). Settled in task 1.1; revisit only if a system feature issue is opened. Routes re-listed after #89: still 24, grouping unchanged.

### Eight routers (triage decision)

- `system`: `/health`, `/models/chat/status`. `quality`: `/quality`, `/connectors` (LLD `features/quality/`). Then `documents`, `chat`, `conversations`, `collections`, `unanswered`, `feedback`.
- Handler function names unchanged, so OpenAPI operation ids are unchanged.

### `Recorder` in `api/deps.py`, temporarily (triage decision)

- **Choice**: Move it next to `get_recorder`, with `# ponytail: chat logic, not a provider; moves to features/chat/service.py in #98`.

### Module-level `app` kept (triage decision)

- `app = create_app()` stays in `api/app.py`.

### OpenAPI fixture (triage decision, widened)

- **Choice**: Task 1.2 writes `tests/fixtures/openapi.json` from `main` (after #89, before the split). The test compares, per path and method: parameters, request body, every response status with its schema (success and the error responses #89 registered), and component schemas. Path and key order are ignored.

## Interfaces

```python
# plumbline/api/app.py
def create_app() -> FastAPI: ...
app = create_app()

# plumbline/features/<name>/routes.py
router = APIRouter()
```

## Data

none

## Risks / Open Questions

- Dependency overrides key on the provider function object; tests must import the same `get_*` objects the routers use (from `api.deps`), or overrides silently stop applying. The existing API tests catch this.
