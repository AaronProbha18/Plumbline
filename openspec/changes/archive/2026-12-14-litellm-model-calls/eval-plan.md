## Applicability

Applies: every model call changes client.

## Dataset

The existing `pdf` and `docx` golden sets.

## Metrics

Per-metric tolerance = the spread between #26's two runs, floor 0.01 (as in #99's eval plan); baseline = the closer of those runs or the latest M1 baseline on `main`, whichever is newer.

| Metric | Tolerance |
| --- | --- |
| pdf faithfulness | 0.034 |
| docx correctness | 0.033 |
| every other metric | 0.01 |

Pre-conditions: the embedding parity gate passed (cosine ≥ 0.9999 per chunk); request parameters match the recorded LangChain values.

## Pass Rule

Every metric within its tolerance. If a metric misses, re-run `main` on the same day before blaming the change.

## How to Run

```bash
# reference M1, baseline models, threshold 0.3, a day with no other answer-quality change
uv run plumbline-eval
```
