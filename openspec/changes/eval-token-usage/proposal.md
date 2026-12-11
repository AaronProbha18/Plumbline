Issue: #113

Depends on #112 (`refactor/112-litellm`, draft PR #204): the chat adapter's `.usage` and the bundled LiteLLM price map. This branch is based on `main` and blocked on #204; implementation starts after #204 merges, with `main` merged in once.

## Why

The eval reports quality and latency but not tokens or cost. The routing spike found the prompt is about 95% of an answer's tokens, so any change that trims the prompt or routes between models must be judged on tokens and cost as well as quality, and the eval cannot show either today.

## What Changes

- The eval runner meters every chat-model call and every judge call per question, from the `.usage` the #112 adapter returns (retry calls included in the answer's total).
- The full report records each question's chat and judge tokens (prompt, completion).
- The shareable summary gains, per connector, a `tokens` block: for the chat model and, separately, the judge, prompt and completion tokens per question (mean, p95), cost per 100 questions, and a count of calls that reported no usage. The summary records the LiteLLM version whose price map gave the costs.
- Cost uses LiteLLM's bundled price map through `infra/models.py`; a model with no price (any local model) reads `"not priced"`, never 0.
- `GET /quality` and the Quality view are unchanged; a test pins that summaries written before this change still load as today.
- Docs: `docs/run/eval-results.md` describes the new fields.

## Non-Goals

- Storing tokens or cost per answer in the database, or showing them in the chat.
- Showing tokens or cost in `GET /quality` or the Quality view.
- Changing prompts, `top_k` or any model call.
- Metering the judge-validation step (it runs once per eval, not per question).

## Capabilities

### New

- none

### Modified

- `answer-evaluation`: the report and summary record token usage and cost per connector.

## Risk

| Area | Yes/No | Note |
| --- | --- | --- |
| Answer quality (retrieval, ranking, chunking, embeddings, prompts, graph) | No | Measures calls only; the graph, prompts and model parameters are untouched. The wrapper forwards `invoke` unchanged. |
| Connector / ingestion | No | |
| Auth / document ACLs | No | |
| Public API or stream contract | Yes | The summary file is read by `GET /quality`; fields are only added, and the loader allowlists what it reads. A back-compat test covers old summaries. |
| Persistence / migration | No | Nothing stored in the database. |
| New external dependency or service | No | Uses `litellm-core`, added by #112. |

## Impact

`backend/src/plumbline/evals/runner.py`, `backend/src/plumbline/infra/models.py` (price lookup), backend tests for both and for the quality loader, `docs/run/eval-results.md`.
