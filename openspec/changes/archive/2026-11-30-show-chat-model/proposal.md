Issue: #42

## Why

The sidebar footer from #33 was meant to name the running chat model, but no API exposes it: it exists only as `PLUMBLINE_LLM` on the backend, and `/quality` returns the measured model, or nothing when no eval report exists.

## What Changes

- `GET /health` adds `chat_model`: the configured `PLUMBLINE_LLM` value, or `null` when unset or empty.
- The sidebar footer fetches `/health` once on load and shows the model id; it shows nothing in its place when the value is null or the request fails.
- The sidebar takes the look of the App Shell design's Sidebar component (restyle only: no new items, routes or status fields), and the model sits in a card marked Configured.

## Non-Goals

- Changing which model is used.
- Showing the embeddings model or the judge.

## Capabilities

### New

- none

### Modified

- `app-shell`: the sidebar footer shows the running chat model, read from `/health`.

## Risk

| Area | Yes/No | Note |
| --- | --- | --- |
| Answer quality (retrieval, ranking, chunking, embeddings, prompts, graph) | No | Reports the configured model id only; nothing that builds an answer changes. |
| Connector / ingestion | No | |
| Auth / document ACLs | No | The model id is not secret and `/health` stays unauthenticated, like the rest of the API today. |
| Public API or stream contract | Yes | `/health` gains an additive `chat_model` field; `status` is unchanged. |
| Persistence / migration | No | |
| New external dependency or service | No | |

## Impact

`backend/src/plumbline/api/app.py`, `backend/tests/test_health.py`, `backend/tests/test_ui_mount.py`; `frontend/src/shell/Sidebar.tsx` and a small fetch helper beside it; the API section of the docs if it lists `/health`.
