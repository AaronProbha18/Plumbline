## Applicability

N/A - no retrieval, prompt, ranking, chunking, model-default or judge change. The reference setup keeps `llama3.1:8b`. Evidence is the CI end-to-end install job (task 4.1) and the benchmark (task 5.1).

## Dataset

None.

## Metrics

| Metric | Baseline | Target / Threshold |
| --- | --- | --- |
| End-to-end install job | none | passes |
| Dry-run parity (`install.sh` vs `install.ps1`) | none | identical for every input |

## Pass Rule

Both CI jobs pass.

## How to Run

```bash
bash install.sh --dry-run --help
```
