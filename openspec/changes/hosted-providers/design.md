## Context

#112 adds `PROVIDERS` in `infra/models.py`: per provider, the LiteLLM prefix for chat and embedding, provider-specific parameters, required environment variable names and a default `api_base`, with startup validation and an AST test that forbids provider branches outside the table. Ollama is its only entry. `docs/run/privacy.md` already tabulates local versus hosted models but says only Ollama is included; the welcome screen says documents "stay on your machine" (`frontend/src/chat/FirstRun.tsx`).

## Decisions

### D1. Table values, not code

Each entry gains `hosted: bool`, and `embedding_prefix` may be `None`. Validation refuses `PLUMBLINE_EMBEDDINGS` for a provider whose `embedding_prefix` is `None` ("anthropic has no embedding models; set PLUMBLINE_EMBEDDINGS to a provider that has them"). Everything else is the existing translation. #112's no-provider-branch test is the proof that no adapter code changed.

- Rejected: a separate list of chat-only providers. A second place to look is a second place to forget.

### D2. Hosted means the table says so

`hosted` is a property of the provider entry. No address or host heuristics.

### D3. Keys

`Settings` reads the variable names each entry lists (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`) as secrets: `repr=False`, never in a log or an error message, which name the variable only. A test sets a sentinel key and asserts it appears in no captured log line, no startup error and no health response. UNVERIFIED: that LiteLLM's own error text never includes the key; the same test covers a failed call with a bad key.

### D4. Saying what leaves

- Startup, once per hosted role: `chat model is hosted by openai: questions and retrieved passages are sent to it` / `embedding model is hosted by openai: every document chunk and each question are sent to it`.
- Health response gains `hosted: {"chat": "openai" | null, "embeddings": "openai" | null}`.
- UI: the welcome step and the Documents upload hint read the health field; when embeddings are hosted they say document text is sent to the provider, when only chat is hosted they say questions and the passages used are sent. Otherwise today's copy.

### D5. Price map

The documented models are checked against LiteLLM's bundled map (`litellm-core` version pinned by #112) by a unit test. The model names are chosen in task 1.4 from the provider's current list; UNVERIFIED until then.

### D6. Smoke tests

Marked `smoke`, one per provider: one short chat call (and one embedding call for OpenAI), `max_tokens` small. Skipped with `"<VAR> not set"` when the key is absent; CI never sets keys, so they never run there.

### D7. Embedding dimension

A hosted embedding model with a different dimension (for example OpenAI's, UNVERIFIED size) is refused by #200's dimension check (409). The docs say switching needs a migration and a re-embed, and is not covered here.

### D8. #116

Whichever of #116 and #203 lands second makes the usage chip say "cost not shown" when the call's recorded model is hosted: the server looks up each recorded `model`'s provider in the table when it serves the usage, never the current setting, so an old local answer stays "local, no cost" after switching. Cost display comes with the follow-up issue.

## Interfaces

```python
@dataclass(frozen=True)
class Provider:
    chat_prefix: str
    embedding_prefix: str | None   # None: no embedding models
    hosted: bool
    key_vars: tuple[str, ...]
    params: dict
    api_base: str | None
```

```json
// GET /health
{ "status": "ok", "chat_model": "openai:...", "hosted": { "chat": "openai", "embeddings": null } }
```

## Data

None.

## Risks / Open Questions

- The `Provider` shape is #112's; field names follow it when it lands.
- Hosted answers are unmeasured; the docs say so.
