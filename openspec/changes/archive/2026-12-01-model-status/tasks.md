## 1. Backend

- [x] 1.1 `model_status.py`: the Ollama check via `/api/tags` (2 s timeout) and the generation fallback for other providers, mapping failures to the three fixed reasons. First confirm against a running Ollama the response shape, the `:latest` tag matching and the default base URL, and encode them in tests (with `httpx` mocked): reachable and present, unreachable, model missing, other error, fallback success and failure.
- [x] 1.2 `GET /models/chat/status` with a 30 s cache, a lock against concurrent checks, and `refresh=true`. Tests: repeated calls within 30 s check once; refresh checks again; no URL, key or exception text in any response; `/health` does not call the check.

## 2. Frontend

- [x] 2.1 `shell/health.ts`: a `useModelStatus` hook that fetches on load, every 60 s, and on demand with `refresh=true`, starting as Checking. Tests with fake timers, including recovery from unavailable to active without a reload.
- [x] 2.2 `Sidebar.tsx`: replace "Configured" with Checking / Active / Unavailable in words, the reason in the tooltip and accessible name; remove the "Configured, not probed" comment. Tests: each state, accessible name, no "Configured" text.
- [x] 2.3 Trigger a `refresh=true` re-check when a chat answer ends in an error event. Test.

## 3. Docs

- [x] 3.1 `docs/architecture/overview.md` (the new route, the cache, `/health` unchanged) and the frontend guide's sidebar notes.
