## Applicability

Applies: `top_k` sets how many chunks reach the prompt.

## Dataset

The existing `pdf` and `docx` golden sets (`evals/connectors/*/golden.yaml`). No new cases.

## Metrics

Per connector: correctness, faithfulness, abstention (gated at 0.80), plus prompt tokens per question (mean, p95) from #113 and latency p95.

## Baseline

`top_k=5`, measured in this change on the same day as `top_k=3`, with the baseline models (`ollama:llama3.1:8b`, judge `ollama:qwen2.5:7b`, embeddings `ollama:nomic-embed-text`) and threshold 0.3 on the reference M1.

## Noise

#26's method: run each setting twice; per metric and connector, noise = the larger of the two settings' run-to-run spreads, floor 0.01.

## Pass Rule

The default becomes 3 only if all hold:

1. At `top_k=3`, correctness, faithfulness and abstention are at or above 0.80 on both connectors in both runs.
2. No metric's `top_k=3` mean is lower than its `top_k=5` mean by more than its noise.
3. The prompt-token saving (mean, both connectors) is larger than its run-to-run spread.

Otherwise the default stays 5, and `verification.md` records the numbers and which condition failed. Either way, the setting ships.

The eval runs on a day with no other answer-quality change in its baseline: not the day of #112's or #200's eval.

## How to Run

```bash
PLUMBLINE_TOP_K=5 uv run plumbline-eval --report evals/reports/top-k-5-run1.json
PLUMBLINE_TOP_K=5 uv run plumbline-eval --report evals/reports/top-k-5-run2.json
PLUMBLINE_TOP_K=3 uv run plumbline-eval --report evals/reports/top-k-3-run1.json
PLUMBLINE_TOP_K=3 uv run plumbline-eval --report evals/reports/top-k-3-run2.json
```
