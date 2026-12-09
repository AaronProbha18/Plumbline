## 1. Gate and baseline (before any replacement)

- [ ] 1.1 Embedding parity: embed every sample-corpus chunk through the current LangChain path and through `litellm.embedding` (`ollama/nomic-embed-text`); compute per-chunk cosine; record min/mean in `verification.md`. Any value < 0.9999: **stop** and report for the re-index decision.
- [ ] 1.2 Record what LangChain sends to Ollama today for chat and judge calls (temperature, context length; from the request body or library defaults, with the source cited) in `design.md`.

## 2. Dependency and supply chain

- [ ] 2.1 Add `litellm-core==1.112.0` (hashes in `uv.lock`; confirm full `litellm` is absent); `[tool.uv] exclude-newer = "7 days"`; CI step failing if `litellm`/`litellm-core` 1.82.7, 1.82.8 or 1.107.0 resolves in `uv.lock`, naming it (shown failing on a doctored copy). Backend guide: the cooldown and how to bump.

## 3. Adapter

- [ ] 3.1 `infra/models.py`: id translation (first-colon split, per-kind provider map: chat `ollama`→`ollama_chat`, embedding `ollama`→`ollama`) and startup validation ("unknown provider X; supported: ollama") wired into the app lifespan and the eval runner. Unit tests: the three translations, the tagged id, an unmapped provider failing at startup.
- [ ] 3.2 Chat adapter (`invoke(str | messages)` → `.content`, `.usage`; explicit temperature and context length from 1.2) and embeddings adapter (`embed_query`, `embed_documents`); `LITELLM_LOCAL_MODEL_COST_MAP=True` for app, runner and image. Tests: explicit parameters asserted; bundled price map; retry message list; same shapes for chat, judge, sweep and status ping; no network on import.

## 4. Remove LangChain model code

- [ ] 4.1 Remove `langchain` model initialisers and the `ollama` extra (`langchain-ollama`); keep LangGraph and `langchain-text-splitters`. Dockerfile: drop `PROVIDER`; CI: `uv sync --locked` without `--extra ollama`. `test_boundaries.py`: only `infra/models.py` imports `litellm`, none import `langchain.chat_models`, `langchain.embeddings` or `langchain_ollama` (with evidence cases).

## 5. Docs

- [ ] 5.1 README model setup, `docs/run/model-providers.md` (remove the build-an-extra recipe; supported: Ollama; others rejected at startup), `docs/run/configuration.md`, `docs/get-started/install.md`, `docs/architecture/overview.md`, backend guide §6. Ids unchanged. `mkdocs build --strict`, `check_links.py`, typos. PR body "Breaking changes".

## 6. Eval

- [ ] 6.1 Full eval on the reference M1, baseline models, threshold 0.3, on a day with no other answer-quality change; compare per `eval-plan.md`; record in `verification.md` and commit the summary per #184's naming.
