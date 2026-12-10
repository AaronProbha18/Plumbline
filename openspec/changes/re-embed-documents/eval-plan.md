## Applicability

Applies. The change regenerates every vector and filters retrieval by model.

## Dataset

`evals/` golden set over the sample corpus (synthetic). No new cases.

## Metrics

| Metric | Baseline | Target / Threshold |
| --- | --- | --- |
| Each golden-set metric (existing gates) | Corpus ingested directly with model B, run twice | Re-embedded (A to B) within the noise margin of direct-B on every metric |
| Wrong citations from model-A chunks, mid-run | n/a | 0 |
| Unanswered entries created for filter-caused abstentions, mid-run | n/a | 0 |

**Noise margin:** run direct-B twice. The margin per metric is the larger of the spread between those two runs and 0.02, recorded here before the re-embedded run.

## Pass Rule

The PR is blocked if:
- any metric of the re-embedded run differs from direct-B by more than the noise margin (then re-embedding isn't equivalent to a fresh index); or
- the mid-run run cites any model-A chunk, or logs any filter-caused abstention as unanswered.

Results go in `eval-report.md`, with the chat, embedding (A and B) and judge model names, the corpus size, and the hardware.

## How to Run

```bash
# Baseline: the configured model is B; the runner indexes its corpus with it
uv run plumbline-eval --report evals/reports/200-direct-b.json
# Mid-run and re-embedded: a harness indexes with A, switches to B, starts the
# re_embed job, stops it about halfway, runs the golden set, then lets it finish
# and runs it again (written in task 2.4)
uv run python evals/re_embed_harness.py --reports evals/reports/200
```

UNVERIFIED: that `plumbline-eval` indexes its corpus itself with the configured model. Task 2.4 confirms this first. If the runner can already index with a given model, the harness is dropped and the runs use the runner directly, and `eval-report.md` says so. Otherwise the harness stays small and reuses the runner's scoring rather than copying it.
