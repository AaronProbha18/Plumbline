## Applicability

Applies. No behaviour should change, but the whole answer path moves.

## Dataset

The existing golden sets for `pdf` and `docx`; no new cases.

## Metrics

Tolerance per metric = the spread between #26's two runs (`evals/baselines/answer-generation-format/agf-run{1,2}.summary.json`), with a floor of 0.01. Baseline = the closer of the two runs.

| Connector | Metric | Run 1 | Run 2 | Tolerance |
| --- | --- | --- | --- | --- |
| pdf | correctness | 0.967 | 0.967 | 0.01 |
| pdf | faithfulness | 0.931 | 0.897 | 0.034 |
| pdf | abstention | 1.0 | 1.0 | 0.01 |
| pdf | hit_rate | 1.0 | 1.0 | 0.01 |
| pdf | retry_rate | 0.0 | 0.0 | 0.01 |
| docx | correctness | 0.867 | 0.9 | 0.033 |
| docx | faithfulness | 0.931 | 0.931 | 0.01 |
| docx | abstention | 0.9 | 0.9 | 0.01 |
| docx | hit_rate | 0.967 | 0.967 | 0.01 |
| docx | retry_rate | 0.025 | 0.025 | 0.01 |
| docx | retry_rescue_rate | 0.0 | 0.0 | 0.01 |

Pre-conditions: retrieval parity passes (chunk ids and ranks identical, scores within 1e-6); prompt parity test passes.

## Pass Rule

Both parity checks pass, and every metric is within its tolerance of the closer baseline run. If parity passes but a metric misses, re-run the eval on `main` at the branch's base; the change passes if it is within tolerance of that run.

## How to Run

```bash
# on main, then on the branch (local db with the samples indexed)
uv run python ../scripts/retrieval_parity.py --out ../.parity/<main|branch>.jsonl
uv run python ../scripts/retrieval_parity.py --compare ../.parity/main.jsonl ../.parity/branch.jsonl
# on the reference M1, baseline models, threshold 0.3
uv run plumbline-eval
```
