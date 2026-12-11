## Applicability

Applies: the outcome may remove the corrective retry from the answering graph.

## Dataset

The existing `pdf` and `docx` golden sets. No new cases.

## Measurement (small model)

`PLUMBLINE_LLM=ollama:qwen2.5:1.5b`; judge, embeddings, threshold and `top_k` as in #26's runs. Two runs, docx and pdf.

Per run and connector, from the report's per-question `retried`, `answerable`, `abstained`, `correct`:

| Retried question ends | Without the retry | Class |
| --- | --- | --- |
| answerable, answered, `correct` true | abstained | rescued |
| abstained (answerable or not) | abstained | neutral |
| answered, and `correct` false or the question is unanswerable | abstained | harmed |

Also recorded: `retry_rate` and `retry_rescue_rate` from each summary.

## Decision Rule

Across both runs and both connectors, keep the retry only if:

1. retried >= 5 in total;
2. rescued > harmed;
3. rescued >= 10% of retried.

Otherwise remove it.

## Baseline (only if removed)

The latest `llama3.1:8b` docx and pdf baselines on `main`. Two runs without the retry; noise per metric by #26's method (spread of two runs, floor 0.01).

## Pass Rule (only if removed)

Every gated metric >= 0.80 in both runs, and none lower than the baseline by more than its noise. A miss blocks the removal; re-run `main` the same day before blaming the change.

## How to Run

Owner's model session, after #112 merges, on a day with no other answer-quality change (not #114's or #200's eval day).

```bash
PLUMBLINE_LLM=ollama:qwen2.5:1.5b uv run plumbline-eval --connectors pdf,docx --report evals/reports/142-qwen15b-run1.json
PLUMBLINE_LLM=ollama:qwen2.5:1.5b uv run plumbline-eval --connectors pdf,docx --report evals/reports/142-qwen15b-run2.json
# if removed, baseline model:
uv run plumbline-eval --connectors pdf,docx --report evals/reports/142-no-retry-run1.json
uv run plumbline-eval --connectors pdf,docx --report evals/reports/142-no-retry-run2.json
```

Summaries are committed under `evals/baselines/retry-small-model/` with the #184 name rule (`<issue>-<variant>-run<N>-<pass|fail>.summary.json`).
