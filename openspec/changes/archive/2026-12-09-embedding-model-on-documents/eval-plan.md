## Applicability

N/A: no retrieval, ranking, prompt or answer change. Retrieval reads the same vectors with the same query; a mismatch only refuses uploads (before any write) and shows a banner.

## Dataset

None.

## Metrics

| Metric | Baseline | Target / Threshold |
| --- | --- | --- |
| n/a | | |

## Pass Rule

The backend and frontend suites, the OpenAPI and response-bytes tests, and the `plumbline-drift` job pass.

## How to Run

```bash
cd backend && uv run pytest
cd frontend && npm test
```
