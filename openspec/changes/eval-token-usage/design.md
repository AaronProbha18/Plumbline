## Context

`evals/runner.py` runs the graph per golden question and scores it with the judge. After #112, every chat and judge call goes through the adapter in `infra/models.py`, whose `invoke` returns `.content` and `.usage` (prompt and completion tokens). One answer can make two chat calls (the corrective retry), or none (refused at the retrieval threshold). `infra/models.py` is the only module allowed to import `litellm` (#112's boundary test).

## Decisions

### D1. Meter in the runner with a pass-through wrapper

`_Metered(model)` forwards `invoke` and adds each result's `.usage` to a running tally; `take()` returns the tally and resets it. The runner wraps the chat model and the judge, calls `take()` after `graph.invoke` (chat) and after `score_question` (judge).

- Rejected: reading usage from graph state. It changes the graph (an answer-quality path) for a measurement.
- Rejected: a LiteLLM callback. It would import `litellm` outside `infra/models.py` and is process-global.

### D2. Per-question totals; refused questions count as zero

A question's chat tokens are the sum over its calls (the retry included). A question refused at the retrieval threshold makes no call and records 0 prompt and 0 completion tokens: that is its real cost. Mean and p95 are over all scored questions; cost per 100 questions = 100 × mean per-question cost.

### D3. Missing usage is never 0

If a call returns no `.usage`, or a field is missing, the question's tokens for that model are `null` and the connector's `unreported` count goes up. Mean, p95 and cost are computed over the questions with usage; when none have it, they are `null`. UNVERIFIED: whether Ollama through LiteLLM always returns usage - confirm in the task 2.1 run against the real adapter.

### D4. Price lookup lives in the adapter

`infra/models.py` gains `token_prices(model_id) -> tuple[float, float] | None`: the input and output price per token from LiteLLM's bundled map (`LITELLM_LOCAL_MODEL_COST_MAP=True`, set by #112), or `None` when the model is not in the map or both prices are 0. The runner writes `"not priced"` for `None`.

UNVERIFIED: the map's key for an id after #112's translation (for example `ollama/llama3.1:8b`), and whether Ollama entries exist with zero prices or are absent. Confirm on `litellm-core==1.112.0` in task 1.1; both cases map to `None`.

Bundled prices go stale, so the summary records `price_map` as the installed LiteLLM version (for example `"litellm-core 1.112.0"`), read through `infra/models.py`.

### D5. Summary carries numbers only

Per connector:

```json
"tokens": {
  "chat":  {"prompt": {"mean": 1830.4, "p95": 2410.0},
            "completion": {"mean": 61.2, "p95": 120.0},
            "cost_per_100": "not priced", "unreported": 0},
  "judge": {"prompt": {...}, "completion": {...},
            "cost_per_100": 0.0412, "unreported": 0}
}
```

Top level: `"price_map": "litellm-core 1.112.0"`. `cost_per_100` is US dollars, rounded to 4 decimals, or `"not priced"`. The full report adds `chat_tokens` and `judge_tokens` (`{"prompt", "completion"}` or `null`) to each question. No prompt, answer text, model key or price table goes into the summary.

### D6. Quality API unchanged

`features/quality/service.py` allowlists the fields it reads, so added fields are ignored. No change there; a test loads a pre-change summary and the same summary with `tokens` added and asserts identical `GET /quality` responses.

## Interfaces

```python
# infra/models.py
def token_prices(model_id: str) -> tuple[float, float] | None:
    """(input, output) USD per token from LiteLLM's bundled map; None if unpriced."""

# evals/runner.py
class _Metered:
    def __init__(self, model): ...
    def invoke(self, *args, **kwargs): ...   # forwards, tallies result.usage
    def take(self) -> dict | None: ...       # {"prompt": int, "completion": int} or None, then reset
```

## Data

None: nothing is stored in the database.

## Risks / Open Questions

- #112's `.usage` shape is its proposal's ("prompt and completion tokens"); field names are confirmed when its task 3.2 lands. `main` is merged in once after #204 merges.
- Judge-validation tokens are not reported (non-goal); add them if eval cost becomes the question.
