## Applicability

N/A: no read or write path changes. Two indexes on foreign-key columns; no query text, retrieval, prompt or model change.

## Dataset

None.

## Metrics

| Metric | Baseline | Target / Threshold |
| --- | --- | --- |
| n/a | | |

## Pass Rule

The backend suite and the `plumbline-drift` job pass.

## How to Run

```bash
cd backend && uv run pytest
```
