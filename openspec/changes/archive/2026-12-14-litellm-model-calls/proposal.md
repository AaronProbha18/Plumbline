Issue: #112

Depends on #26 (merged; its run-to-run spread is the tolerance). Lands on a day with no other answer-quality change.

## Why

Model calls go through LangChain's `init_chat_model` / `init_embeddings`, each provider needs its own LangChain package (today the `ollama` extra), and there is no common token usage or cost per call. LiteLLM gives one client for every provider with usage on each call.

## What Changes

- **One adapter, `infra/models.py`**, is the only module that imports `litellm` (`litellm-core==1.112.0`, pinned with hashes). It keeps today's interfaces, so the graph, judge, starter-question sweep and their fakes don't change:
  - chat: `.invoke(str | list[message])` → an object with `.content` and `.usage` (prompt and completion tokens), via `litellm.completion`; used by chat answers (including the retry's message list), the eval judge, the starter-question sweep and the model status ping;
  - embeddings: `embed_query` / `embed_documents` via `litellm.embedding`.
- **Model ids keep the `provider:model` form** everywhere outside the adapter (`.env`, stored answers, eval summaries, `install-defaults.json`). The adapter translates: split on the **first** colon (Ollama tags survive), then look the provider up in one `PROVIDERS` table (per provider: LiteLLM prefix per call kind, provider-specific parameters such as Ollama's `num_ctx`, required env var names, default `api_base`); the adapter never branches on a provider name. The table is the supported set, and today that's `ollama` only (the only provider the docs list): chat → `ollama_chat/…` (Ollama's `/api/chat`, as LangChain's `ChatOllama` uses today), embeddings → `ollama/…`.
- **Unknown providers are rejected at startup**, by the app and the eval runner: "unknown provider X; supported: ollama". The error appears where the setting lives, not inside the first chat request.
- **Explicit request parameters:** `temperature` and the context length are set on every call, at the values LangChain sends to Ollama today (recorded in task 1.2).
- **Bundled price map:** `LITELLM_LOCAL_MODEL_COST_MAP=True` for the app, the eval runner and the Docker image.
- **Supply chain:** `[tool.uv] exclude-newer = "7 days"` in `backend/pyproject.toml` (relative spans verified on uv 0.11.26); a CI check fails if `litellm` or `litellm-core` 1.82.7, 1.82.8 or 1.107.0 resolves in `uv.lock`, naming the version.
- **Removed:** `langchain` (model initialisers) and the `ollama` extra (`langchain-ollama`); the Docker `PROVIDER` build argument; the docs recipe for building a provider extra. LangGraph and `langchain-text-splitters` stay.
- **Gate first:** every sample-corpus chunk is embedded both ways; any cosine similarity below 0.9999 stops the change for a re-index decision.

## Breaking changes

- The `ollama` extra and `--build-arg PROVIDER=…` are gone: `uv sync --extra ollama` and `docker compose build --build-arg PROVIDER=ollama` change (LiteLLM needs no provider package).
- The "Other providers" build recipe in `docs/run/model-providers.md` is removed: only Ollama is supported, and other providers are rejected at startup until they are added to the map with a test.
- Other providers return in #203 (OpenAI and Anthropic first, then others), with #112 as its prerequisite.
- Model ids do **not** change.

## Impact

- `backend/src/plumbline/infra/models.py`, `api/deps.py` (lazy wrappers), `evals/runner.py` (startup validation, env), `backend/pyproject.toml`, `uv.lock`, `Dockerfile`, `.github/workflows/ci.yml`, `tests/test_boundaries.py`, model tests.
- Docs: README model setup, `docs/run/model-providers.md`, `docs/run/configuration.md`, `docs/get-started/install.md`, `docs/architecture/overview.md`, the backend guide (§6 and the cooldown).
- Answer quality: labelled. No database change.
