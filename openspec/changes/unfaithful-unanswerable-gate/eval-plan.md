## Applicability

Does not apply as a quality comparison: the change adds a gate and touches no retrieval, prompt, model or judge path, so answers do not change. One full run confirms the gate's output.

## Dataset

The existing `pdf` and `docx` golden sets. No new cases.

## Metrics

Per connector: the existing gated metrics (unchanged), plus `unfaithful_unanswerable` new, listed and stale.

## Baseline

The latest committed baseline summary on `main`; metric values are expected unchanged within run-to-run noise.

## Noise

Not applicable: no metric comparison is gated by this change.

## Pass Rule

One full run on the baseline models passes when:

1. Exit code and per-connector `result` follow the gated metrics and `new` offenders (D4).
2. If q31 is answered unfaithfully, it appears under `listed`, not `new`; if it is refused or faithful, it appears under `stale`.
3. Older summaries still load in `GET /quality`.

`verification.md` records the summary's `unfaithful_unanswerable` per connector.

## How to Run

```bash
uv run plumbline-eval --report evals/reports/236-gate-run1.json
```
