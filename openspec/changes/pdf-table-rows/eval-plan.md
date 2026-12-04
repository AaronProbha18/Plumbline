## Applicability

Applies: every PDF's section text changes, so chunk boundaries change for every PDF with a table, not only the one q21 uses.

## Dataset

`evals/connectors/pdf/golden.yaml` and its corpus (30 answerable questions plus unanswerable ones). No new cases. The golden set has one question that depends on a table row (q21), so it can show this change helps on one question only. Table questions for the golden set are a separate issue.

## Baseline

#26's two committed PDF runs: `evals/baselines/answer-generation-format/agf-run1.summary.json` and `agf-run2.summary.json` (commit `ff824fc`; Apple M1; judge `ollama:qwen2.5:7b`; threshold 0.3; top-k 5). No new pre-run; answering code is unchanged since (#130 and #131 touched serialisation and types only). The only failing PDF question in both is **q21** ("abstained, source retrieved"). See `verification.md` (2.1).

## Runs

**Post** (task 4.1): the PDF eval **twice** on the M1 with judge `qwen2.5:7b`, same settings as the baseline, matching #26's two runs. No DOCX run: the change touches only the PDF connector. If it turns out to touch shared code (chunking, for example), add one DOCX run, compared with #26's DOCX runs (`agf-run1/2`, M1), not the CPU-host baseline.

## Run-to-run variation

From the baseline pair: correctness 0.967 / 0.967 (spread 0.000), faithfulness 0.931 / 0.897 (spread 0.034), abstention 1.0 / 1.0, hit-rate 1.0 / 1.0.

## Metrics

| Metric | Baseline (agf-run1 / run2) | Target / Threshold |
| --- | --- | --- |
| PDF q21 | fails both runs | answered with a citation in both post runs |
| PDF other questions | pass in both | none that passed now fails; compared question by question, not by totals |
| PDF correctness | 0.967 / 0.967 | not below 0.967 |
| PDF faithfulness | 0.931 / 0.897 | not below 0.897 |
| PDF abstention | 1.0 / 1.0 | not below 1.0 |
| PDF retrieval hit-rate@5 | 1.0 / 1.0 | not below 1.0 |

## Pass Rule

Merge is blocked unless q21 is answered with a citation in both post runs and no other PDF question regresses (failure lists compared question by question) and the metrics above hold. A single-question effect (0.033) is smaller than the faithfulness noise, so no correctness-rise threshold is used.

**Outcome if q21 still fails:** if q21 still abstains but the extracted text of `trail-ebike-manual` p. 1 shows the `Frame sizes` row with its cells on one line, record "the parsing fix is right; the remaining failure is the negation question (it is a "no" answer)". That is a useful result and not a failed change: the change then merges if nothing else regresses, and the negation failure goes to a separate follow-up.

## How to Run

```bash
cd backend
uv run plumbline-eval --connectors pdf   # twice, on the M1, PLUMBLINE_JUDGE_LLM=ollama:qwen2.5:7b
```
