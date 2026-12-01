Issue: #82

## Why

The sidebar's Model card shows a green "Configured" badge whenever `PLUMBLINE_LLM` is set, even when Ollama is stopped, unreachable or missing the model, so a person only finds out when a question fails.

## What Changes

- New `GET /models/chat/status` → `{"status": "active" | "unavailable", "reason": str | null}`. For an `ollama:` model it asks the Ollama server which models it has (`GET {base}/api/tags`, 2 s timeout); for any other provider it sends one tiny prompt through `models.chat_model()`. The result is cached in memory for 30 s; `?refresh=true` skips the cache.
- Reasons are a fixed set: "Model server not reachable", "Model not installed", "Model check failed". No URLs, keys or exception text reach the client.
- `GET /health` is unchanged and never calls the model.
- The sidebar Model card shows Checking, Active or Unavailable (with the reason in the tooltip and accessible name) instead of "Configured". It checks on load, every 60 s, and with `refresh=true` after a failed chat answer.
- Docs: architecture overview (the new route) and the frontend guide's sidebar notes.

## Non-Goals

- Checking the embedding or judge model.
- Switching or pulling models from the UI.
- Changing how answers are produced.

## Capabilities

### New

- `model-status`: the chat model status endpoint and its cache.

### Modified

- `app-shell`: the Model card shows the checked status instead of "Configured".

## Risk

| Area | Yes/No | Note |
| --- | --- | --- |
| Answer quality (retrieval, ranking, chunking, embeddings, prompts, graph) | No | Reads model availability; answering is unchanged. |
| Connector / ingestion | No | |
| Auth / document ACLs | No | The response holds a status and a fixed reason, nothing sensitive. |
| Public API or stream contract | Yes | New read-only `GET /models/chat/status`. |
| Persistence / migration | No | In-memory cache only. |
| New external dependency or service | No | Uses `httpx`, already a dependency, and the model provider already configured. |

## Impact

New `backend/src/plumbline/model_status.py`, `backend/src/plumbline/api/app.py`, backend tests; `frontend/src/shell/health.ts`, `frontend/src/shell/Sidebar.tsx`, `frontend/src/App.tsx` (re-check after a failed answer), frontend tests; `docs/architecture/overview.md`, the frontend guide.
