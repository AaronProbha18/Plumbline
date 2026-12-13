## Context

`DEFAULT_TOP_K = 5` (`answering/retrieval.py`) is passed explicitly by the eval runner and the starter-question job (`api/app.py:60`); chat (`features/chat/service.py`) and the Unanswered re-check (`features/unanswered/service.py`) rely on `build_graph`'s default. `Settings` is the only environment reader (#91). `GET /quality` marks a result not current when the chat model, embedding model or threshold differs.

## Decisions

### D1. One setting in `Settings`, passed explicitly

`Settings.top_k` from `PLUMBLINE_TOP_K`, default 5. `build_graph` loses its `top_k` default, so every caller must pass it, and a missed caller fails at the type level and in tests instead of silently using 5. `DEFAULT_TOP_K` moves next to `DEFAULT_ABSTAIN_THRESHOLD`.

- Rejected: keep the graph default and override at some callers. That is how the re-check and chat would drift from the eval.

### D2. Range 1-20

Not an integer, below 1 or above 20: `InvalidSettingError("PLUMBLINE_TOP_K must be an integer from 1 to 20")`, so the app and the eval refuse to start (the message never echoes the value, as for every setting).

Why 20: chunks are at most 1,000 characters (`ingest/chunking.py`), roughly 250 tokens, so 20 chunks are about 5,000 tokens plus the prompt. That fits the 8,192-token context the baseline models are run with; above it, Ollama drops the start of the prompt without an error. UNVERIFIED: the context length the app sends Ollama today; #112's task 1.2 records it. If it is below 8,192, lower the bound to fit and say so in `configuration.md`. A bound read from each model's context is a non-goal.

### D3. A summary without `top_k` counts as 5

`git log -S DEFAULT_TOP_K` and `git log -G "top_k.*= *[0-9]"`: `top_k` was 5 from the first answer graph (2fd14a7, 2026-11-17) through every later change (669ae59, 531c76e, 628f54b, 5f55588), and every summary since #19 (476445a, 2026-11-25) writes `"top_k"`. So a summary lacking it was made at 5. A `top_k` that is present but not a positive integer makes the summary "not measured", like a bad threshold.

### D4. Quality comparison

`differs["top_k"] = summary_top_k != settings.top_k`. `config_differences` gains `"top_k"`; the frontend label is "retrieved chunks" ("This result is not current: different retrieved chunks").

## Interfaces

```python
# core/settings.py
DEFAULT_TOP_K = 5
TOP_K_RANGE = (1, 20)

@dataclass(frozen=True)
class Settings:
    ...
    top_k: int = DEFAULT_TOP_K

# answering/graph.py
def build_graph(retriever, llm, threshold: float, top_k: int): ...
```

```ts
// frontend/src/quality/api.ts
config_differences: ('chat' | 'embeddings' | 'threshold' | 'top_k')[]
```

## Data

None.

## Risks / Open Questions

- The eval decides the default; a quality drop within noise still counts as holding (see `eval-plan.md`).
- #112 changes the model client; this eval must not share a baseline day with #112's or #200's.
