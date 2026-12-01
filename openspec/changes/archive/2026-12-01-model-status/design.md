## Context

`models.chat_model()` builds the chat model from `PLUMBLINE_LLM` (`provider:model`) and optional `PLUMBLINE_MODEL_BASE_URL`. `GET /health` returns `{"status": "ok", "chat_model": ...}` and is also the container liveness check. The sidebar's Model card (`Sidebar.tsx`) shows the id from `/health` with a "Configured" badge; `shell/health.ts` fetches it.

## Decisions

### A separate status endpoint (triage decision)

- **Choice**: `GET /models/chat/status`. `/health` stays as is.
- **Alternatives**: A field on `/health` (rejected: `/health` must stay fast for liveness checks, and a model check can take seconds).
- **ADR**: none (local to this change)

### Ollama lookup, generation fallback (triage decision)

- **Choice**: Provider `ollama` → `httpx.get(f"{base}/api/tags", timeout=2)`; active when the configured model name matches an entry. Any other provider → `chat_model().invoke("ping")` with a short timeout; active when it returns.
- **Alternatives**: Generation for every provider (rejected: seconds of CPU and a model load on each check for the local default). Ollama only (rejected: other providers would have no status).
- UNVERIFIED - confirm by calling a running Ollama in task 1.1: the `/api/tags` response shape (believed `{"models": [{"name": "llama3.1:8b", ...}]}`), whether a configured name without a tag matches `<name>:latest`, and the default base URL when `PLUMBLINE_MODEL_BASE_URL` is unset (believed `http://localhost:11434`). Record the findings in the task's tests.

### Active = reachable and present (triage decision)

- Loaded-in-memory is not required.

### Server cache (triage decision)

- **Choice**: Module-level `(result, checked_at)`, 30 s TTL, per process; `refresh=true` bypasses it. A lock keeps concurrent requests to one check.
- **Why**: Repeated page loads within 30 s check at most once.

### Fixed reasons (triage decision)

- `httpx.ConnectError` / timeout → "Model server not reachable"; model absent from the list → "Model not installed"; anything else (including fallback failures) → "Model check failed". The exception is logged server-side only.

### UI re-checks (triage decision)

- On load, every 60 s while the app is open, and with `refresh=true` after a chat answer ends in an `error` event. Status is Checking until the first result.

## Interfaces

```python
# GET /models/chat/status[?refresh=true]
{"status": "active", "reason": None}
{"status": "unavailable", "reason": "Model server not reachable"}
# 200 in both cases; no model configured -> {"status": "unavailable", "reason": "No model configured"}
```

```ts
type ModelStatus = { status: 'active' | 'unavailable'; reason: string | null }
```

## Data

none

## Risks / Open Questions

- The generation fallback costs a request per 30 s to a hosted provider while the app is open. Accepted; only the local Ollama path is used today.
