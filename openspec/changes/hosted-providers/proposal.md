Issue: #203

Depends on #112 (PR #204): the `PROVIDERS` table and the LiteLLM adapter in `infra/models.py`. Implementation starts after #204 merges; `main` is merged in once then.

## Why

After #112 every model call goes through LiteLLM, but only Ollama is in the provider table and every other provider is refused at startup. Supporting hosted providers was a main reason to adopt LiteLLM, and doing it safely means saying, in the app and the docs, what leaves the machine.

## What Changes

- `PROVIDERS` entries for `openai` (chat and embeddings) and `anthropic` (chat only: no embedding prefix, a table value). Each entry also says whether the provider is hosted. No adapter code changes: #112's no-provider-branch test still passes.
- `PLUMBLINE_EMBEDDINGS=anthropic:...` is refused at startup with a message saying Anthropic has no embedding models. An unknown provider is refused naming every supported provider.
- API keys (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, the names LiteLLM reads) are read from the environment through `Settings`, never logged or echoed in an error.
- When a hosted provider is configured: startup logs one line naming the provider and what it receives; the health endpoint says which roles are hosted and by whom; the welcome screen and the Documents upload hint name the provider and what is sent, in place of "They stay on your machine."
- Price-map coverage for the documented models in LiteLLM's bundled map.
- One opt-in smoke test per provider: one short real call, skipped with a reason naming the variable when the key is not set (so always skipped in CI).
- Docs: a `model-providers.md` section per provider (id format, key variable name, what is sent, "not measured against the 0.80 gate", Anthropic chat-only), and updates to `privacy.md` and `your-data.md`. Switching to an embedding model of another dimension is refused by #200's dimension check (409) and needs a migration and a re-embed, not covered here.
- #116 interplay: whichever of #116 and #203 lands second makes the usage chip say "cost not shown" when the call's recorded model is hosted, never "local, no cost".

## Non-Goals

- Showing cost for hosted models (follow-up issue).
- Providers other than OpenAI and Anthropic.
- Evals of hosted models; changing defaults (they stay Ollama).
- Migrations for a different embedding dimension.
- Provider fallback.

## Capabilities

### New

- none

### Modified

- `model-calls` (from #112): hosted providers in the table, chat-only providers, key handling, disclosure of what leaves the machine.

## Risk

| Area | Yes/No | Note |
| --- | --- | --- |
| Answer quality (retrieval, ranking, chunking, embeddings, prompts, graph) | No | Defaults stay Ollama and its entry is unchanged; answers differ only for someone who configures a hosted model, documented as not measured. |
| Connector / ingestion | No | |
| Auth / document ACLs | No | No access-control change; the privacy change is disclosure, covered below. |
| Public API or stream contract | Yes | The health endpoint gains which roles are hosted; new environment variables. |
| Persistence / migration | No | |
| New external dependency or service | Yes | OpenAI and Anthropic APIs, only when configured. Questions, passages and (for hosted embeddings) every chunk go to them. |

## Impact

`infra/models.py`, `core/settings.py`, `api/app.py` (startup line), `features/system` (health), frontend `chat/FirstRun.tsx` and the Documents upload hint; backend tests including smoke tests; `docs/run/model-providers.md`, `privacy.md`, `your-data.md`, `configuration.md`. If #116 has landed: its usage chip.
