## Applicability

Applies: the retrieval query changes. The eval corpus has no collections, so the eval runs with All documents only and proves that path is unchanged (triage decision). Scoped correctness is covered by deterministic retrieval tests (tasks 2.1), not the eval.

## Dataset

Every connector's existing golden set under `evals/connectors/<name>/golden.yaml`. No new cases.

## Metrics

| Metric | Baseline | Target / Threshold |
| --- | --- | --- |
| Retrieval hit-rate@5 | latest committed summary in `evals/baselines/` | no drop |
| Answer correctness (judge) | same | no drop beyond run-to-run noise recorded in the baseline |
| Abstention on unanswerable questions | same | no drop |
| Latency p95 | same | no more than 10% higher |

## Pass Rule

Any metric below its threshold blocks merge (AGENTS.md rule 4). Results and the baseline file used go in `verification.md`; the run's summary is committed under `evals/baselines/scope-chat-collections/`.

## How to Run

```bash
cd backend && uv run plumbline-eval
```
