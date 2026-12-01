## Applicability

Applies: every PDF's section text changes.

## Dataset

`evals/connectors/pdf/golden.yaml` and its corpus (30 answerable questions plus unanswerable ones); `evals/connectors/docx/golden.yaml` as the unchanged control. No new cases.

## Runs

1. **Pre** (task 2.1): PDF eval once at the rebased commit, on the machine that does the post run. Gives the baseline and the failing question ids.
2. **Post** (task 4.1): PDF eval once and DOCX eval once, same machine and settings.

## Run-to-run variation

Not measured by this change. Use #26's figure if it has merged; otherwise use **0.10** for correctness, the PDF spread between the two committed runs at the same settings (`rename-to-plumbline/post-rename` 0.833 vs `windows-cpu` 0.733). That spread mixes host and run noise, so it is a conservative upper bound.

## Metrics

| Metric | Baseline | Target / Threshold |
| --- | --- | --- |
| PDF correctness | pre run | higher by more than the variation |
| PDF faithfulness | pre run | no drop beyond the variation |
| PDF abstention on unanswerable questions | pre run | no drop beyond the variation |
| PDF retrieval hit-rate@5 | pre run | no drop beyond the variation |
| DOCX metrics | `rename-to-plumbline/windows-cpu.summary.json` | within the variation (connector untouched) |

## Pass Rule

Merge is blocked unless PDF correctness rises by more than the variation and no other PDF or DOCX metric drops beyond it. `verification.md` lists the previously failing question ids and which now pass.

## How to Run

```bash
cd backend
uv run plumbline-eval --connectors pdf
uv run plumbline-eval --connectors docx
```
