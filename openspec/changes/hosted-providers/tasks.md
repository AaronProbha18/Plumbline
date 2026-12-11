Starts after #204 (#112) merges: merge `main` in once, then begin.

## 1. Providers

- [ ] 1.1 Provider table: `hosted` and an optional `embedding_prefix` (design D1, D2); refuse embeddings for a provider without them; the unknown-provider message lists every provider. Tests: Ollama unchanged; chat-only refusal message; unknown-provider message.
- [ ] 1.2 `openai` (chat and embeddings) and `anthropic` (chat only) entries with their key variable names. Tests: id translation for both; #112's no-provider-branch test passes unchanged.
- [ ] 1.3 Keys through `Settings` (D3). Test: a sentinel key appears in no log line, startup error, health response or failed-call error.
- [ ] 1.4 Choose the documented models from each provider's current list; unit test that each is in LiteLLM's bundled price map (D5).

## 2. Disclosure and smoke tests

- [ ] 2.1 Startup line per hosted role and the health endpoint's `hosted` field (D4). Tests: hosted chat, hosted embeddings, all local (no line, nulls).
- [ ] 2.2 Frontend: welcome step and Documents upload hint name the provider and what is sent when hosted; today's copy when local. If #116 has landed, its chip says "cost not shown" when the call's recorded model is hosted, from that model's provider in the table, not the current setting (D8). Tests per case.
- [ ] 2.3 Smoke tests (D6): one short call per provider, skipped with "<VAR> not set"; confirm CI skips them.

## 3. Docs

- [ ] 3.1 `model-providers.md` sections per provider (id format, key variable, what is sent, not measured against the 0.80 gate, Anthropic chat-only, the 409 dimension note); `privacy.md` drops "Only Ollama is included today"; `your-data.md` says what leaves and to whom; `configuration.md` lists the key variables. `mkdocs build --strict`, `check_links.py`.
