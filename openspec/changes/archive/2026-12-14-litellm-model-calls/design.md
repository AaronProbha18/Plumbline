## Context

After #182 the model factories live in `infra/models.py`, wrapped lazily by `api/deps.py`. Call sites: `answering/graph.py` (`llm.invoke(prompt)` and, on retry, `llm.invoke([(role, text), …])`), `evals/judge.py`, `features/starter_questions/service.py`, `infra/model_status.py`, and embeddings through `embed_query` / `embed_documents`.

## Decisions

1. **Adapter keeps today's surface.** A small chat class with `invoke(str | list[tuple[str, str]])` returning an object with `.content` and `.usage`; an embeddings class with `embed_query` / `embed_documents`. No caller changes; fake-model tests stay.
2. **Public ids unchanged; one provider table.** `infra/models.py` holds `PROVIDERS`, one entry per provider: the LiteLLM prefix per call kind (`chat`, `embedding`), the provider-specific request parameters it accepts (for Ollama: `num_ctx`), the required environment variables (names only; none for Ollama), and the default `api_base` (Ollama: `http://localhost:11434`, overridden by `PLUMBLINE_MODEL_BASE_URL`). Translation is `provider, model = id.split(":", 1)` then `PROVIDERS[provider].prefix[kind] + "/" + model`. The Ollama chat prefix is `ollama_chat`: LiteLLM's `ollama/` calls `/api/generate`, while LangChain's `ChatOllama` (today) calls `/api/chat`; switching endpoints would change prompts, an answer-quality change this refactor must not make. **The adapter reads the table and never branches on a provider name**; a test enforces it (an AST check of `infra/models.py`: no provider-name string literal outside the `PROVIDERS` literal, and no comparison against the provider variable). Adding a provider (#203) changes only the table, its settings docs and a smoke test.
3. **Unknown providers fail at startup** (app lifespan and eval runner start): "not in the table", naming the supported set; a provider whose required environment variables are unset fails the same way, naming the variables. Only providers with a documented LiteLLM prefix and a unit test enter the table; today that's Ollama, the only documented provider.
4. **Request parameters pinned** to today's effective values (task 1.2 records what LangChain sends to Ollama), set on every call so a library upgrade can't change them.
5. **Cooldown via uv:** `exclude-newer = "7 days"`. Checked in a scratch project with uv 0.11.26: `"7 days"` and `"P7D"` both resolve, and the lock records an exclude-newer span.
6. **Gate:** embedding parity (cosine ≥ 0.9999 per chunk, sample corpus) before any other task proceeds.

## Risks

- The provider set shrinks to Ollama on paper: it was the only one documented, but anyone who followed the generic recipe for another provider is broken. Called out under Breaking changes.

## Recorded LangChain request parameters (task 1.2)

Source: `langchain_ollama.ChatOllama._chat_params` (installed `langchain-ollama`): `options` holds only the fields that are not `None`; every field defaults to `None`, so nothing else is sent. `chat_model` passes `temperature=0`; `judge_model` passes none.

| Call | temperature | context length (`num_ctx`) |
| --- | --- | --- |
| chat (`chat_model`) | `0` (sent) | not sent; the server's default |
| judge (`judge_model`) | not sent; the server's default | not sent; the server's default |

Effective values:

- **Context length: 4096.** Measured on Ollama 0.40.16 with `llama3.1:8b`: a chat request without `num_ctx`, then `GET /api/ps` reported `context_length: 4096`. That is the server default, not a LangChain default, so it moves with the server (`OLLAMA_CONTEXT_LENGTH`) or a model's Modelfile `num_ctx`.
- **Judge temperature: 0.8.** With no temperature sent, Ollama uses the model's Modelfile value if it has one, else its built-in default. `/api/show` for the judge model `qwen2.5:7b` (the `.env.example` value) lists no `temperature` parameter, so the built-in default applies: 0.8 (Ollama's `docs/modelfile.mdx`, parameter table: "temperature ... (Default: 0.8)"). The chat model's temperature is sent explicitly (0), so its Modelfile never mattered. Checked on the local Ollama (0.40.16); the reference M1 must confirm the judge model's parameters in the eval session (task 6.1).

Task 3.2 pins `temperature=0` and `num_ctx=4096` for chat, and `temperature=0.8` and `num_ctx=4096` for the judge.
