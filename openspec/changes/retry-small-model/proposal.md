Issue: #142

Depends on #112 (LiteLLM model client). The measurement runs after #204 merges, in the owner's model session, on its own baseline day: not the day of #114's or #200's evals.

## Why

The corrective retry (#26) ran on 1 of 40 docx questions per run with `llama3.1:8b`, and that one ended refused, which it would have done without the retry. Nothing shows the retry earns its second model call, and it is unmeasured on a weaker model such as the dev model `qwen2.5:1.5b`.

## What Changes

- Run the docx and pdf evals twice with `PLUMBLINE_LLM=ollama:qwen2.5:1.5b`, other settings as in #26's runs, and commit both summaries.
- From each report's per-question fields, classify every retried question as rescued, neutral or harmed (table in `eval-plan.md`), with no runner change.
- Keep the retry only if: at least 5 questions retried in total across both runs and both connectors, rescues > harms, and rescues >= 10% of retried. Otherwise remove it.
- Keep: document the numbers and the reason in the backend guide's answering section.
- Remove: delete the retry from `answering/graph.py` (a reply without a valid citation abstains at once; a citation-only reply is still never shown), the retry fields and metrics from the eval runner and report, and the requirements naming them; then a two-run eval on the baseline model `llama3.1:8b`, docx and pdf, showing no regression.

## Non-Goals

- Changing the prompt, threshold, golden sets or judge.
- Using the small model as a gate, or as #26's pass result.
- Changing the eval runner to classify retries (the classification is read from reports).

## Capabilities

### New

- none

### Modified

- `cited-answering`: the corrective retry is kept or removed on the measured evidence.
- `answer-evaluation`: only if removed, the per-question `retried` and the `retry_rate` / `retry_rescue_rate` metrics go.

## Risk

| Area | Yes/No | Note |
| --- | --- | --- |
| Answer quality (retrieval, ranking, chunking, embeddings, prompts, graph) | Yes | Removing the retry changes the graph: replies it rescued would abstain. Removal needs its own two-run baseline eval. |
| Connector / ingestion | No | |
| Auth / document ACLs | No | |
| Public API or stream contract | No | The eval report loses `retried` and two metrics if removed; `GET /quality` does not read them. |
| Persistence / migration | No | |
| New external dependency or service | No | |

## Impact

`evals/baselines/` (summaries), `verification.md`. If removed: `answering/graph.py`, `evals/scoring.py`, `evals/runner.py` and their tests; `docs/architecture/overview.md`, `docs/guides/backend-development-guide.md`. Other plans that use the retry: #116 (retry reason codes) and #205 (retry span) drop them if this lands first.
