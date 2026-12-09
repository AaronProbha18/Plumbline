## Context

After #182 the model factories live in `infra/models.py`, wrapped lazily by `api/deps.py`. Call sites: `answering/graph.py` (`llm.invoke(prompt)` and, on retry, `llm.invoke([(role, text), …])`), `evals/judge.py`, `features/starter_questions/service.py`, `infra/model_status.py`, and embeddings through `embed_query` / `embed_documents`.

## Decisions

1. **Adapter keeps today's surface.** A small chat class with `invoke(str | list[tuple[str, str]])` returning an object with `.content` and `.usage`; an embeddings class with `embed_query` / `embed_documents`. No caller changes; fake-model tests stay.
2. **Public ids unchanged; the adapter translates.** `provider, model = id.split(":", 1)`, then `PROVIDERS[kind][provider] + "/" + model`. `PROVIDERS = {"chat": {"ollama": "ollama_chat"}, "embedding": {"ollama": "ollama"}}`. `ollama_chat` matters: LiteLLM's `ollama/` calls `/api/generate`, while LangChain's `ChatOllama` (today) calls `/api/chat`; switching endpoints would change prompts, an answer-quality change this refactor must not make.
3. **Unknown providers fail at startup** (app lifespan and eval runner start), naming the supported set. Only providers with a documented LiteLLM prefix and a unit test enter the map; today that's Ollama, the only documented provider.
4. **Request parameters pinned** to today's effective values (task 1.2 records what LangChain sends to Ollama), set on every call so a library upgrade can't change them.
5. **Cooldown via uv:** `exclude-newer = "7 days"`. Checked in a scratch project with uv 0.11.26: `"7 days"` and `"P7D"` both resolve, and the lock records an exclude-newer span.
6. **Gate:** embedding parity (cosine ≥ 0.9999 per chunk, sample corpus) before any other task proceeds.

## Risks

- The provider set shrinks to Ollama on paper: it was the only one documented, but anyone who followed the generic recipe for another provider is broken. Called out under Breaking changes.
