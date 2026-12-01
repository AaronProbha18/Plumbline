## Applicability

Applies: every PDF's section text changes.

## Dataset

`evals/connectors/pdf/golden.yaml` and its corpus (30 answerable questions plus unanswerable ones); `evals/connectors/docx/golden.yaml` as the unchanged control. No new cases.

## Metrics

| Metric | Baseline | Target / Threshold |
| --- | --- | --- |
| PDF correctness | fresh run at the rebased commit (task 2.1); 7.4 baseline was 0.700 | higher by more than the measured run-to-run variation |
| PDF faithfulness | same fresh run | no drop beyond variation |
| PDF abstention on unanswerable questions | same fresh run | no drop beyond variation |
| PDF retrieval hit-rate@5 | same fresh run | no drop beyond variation |
| DOCX metrics | fresh DOCX run at the rebased commit | unchanged within variation |

Run-to-run variation: #26's figure if merged first, otherwise two identical PDF baseline runs (task 2.1).

## Pass Rule

Merge is blocked unless PDF correctness rises by more than the variation and no other PDF or DOCX metric drops beyond it. `verification.md` lists the previously failing question ids and which now pass.

## How to Run

```bash
cd backend
uv run plumbline-eval --connectors pdf
uv run plumbline-eval --connectors docx
```
