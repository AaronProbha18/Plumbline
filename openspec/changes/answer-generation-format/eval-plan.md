## Applicability

Applies: the generate prompt, the graph's retry logic and the chat model's sampling change.

## Dataset

The existing golden sets, unchanged: `evals/connectors/docx/golden.yaml` and
`evals/connectors/pdf/golden.yaml` (40 questions each; 30 answerable). No
new cases; golden answers are never edited.

## Metrics

Baseline: rag-foundation 7.4, run A (threshold 0.3), M1, commit `476445a`,
evidence in `evals/baselines/rag-foundation/m1-7.4-t030.summary.json`.

| Metric | Baseline docx / pdf | Target / Threshold |
| --- | --- | --- |
| Answer correctness | 0.767 / 0.700 | >= 0.80 per connector, in **both** runs (gate) |
| Faithfulness | 0.897 / 0.875 | >= 0.80 per connector, in both runs (gate) |
| Abstention on unanswerable | 1.000 / 1.000 | >= 0.80 per connector, in both runs (gate) |
| Retrieval hit-rate@5 | 0.967 / 1.000 | tracked; should not move (retrieval unchanged) |
| Judge agreement with human labels | correctness 1.0, faithfulness 0.9 | >= 0.80, or no gate result |
| Latency p95 per answer | 61.0 s / 58.0 s | tracked only (the retry adds calls on failures) |
| Run-to-run spread (run 1 vs run 2, per metric) | not measured | recorded; no threshold |

Also recorded per run, as in 7.4: the failure-cause table (abstained with
the source retrieved, citation-only, wrong, retrieval missed), now with
`support_rank`/`support_score` for each failure.

## Pass Rule

Merge is blocked unless both runs:
- validate the judge (>= 0.80 agreement), and
- meet correctness, faithfulness and abstention >= 0.80 on both `docx`
  and `pdf`.

The models are the baseline's, with threshold 0.3 and top_k 5. Changing
the threshold, golden sets or judge to pass is not allowed. A larger chat
model may be run as a labelled comparison only; it never counts as the
pass.

## How to Run (runsheet)

Run on the reference M1 (Ollama native), from a clean checkout of the
branch, one run at a time. Never run the two in parallel.

**0. Machine quiet (latency is compared with the baseline's 61.0 s / 58.0 s p95)**

```bash
# Quit every other app that uses the GPU or a lot of memory; no other
# eval, chat or Ollama client may run. Then:
ollama ps                       # nothing loaded, or only the models below
pmset -g batt | head -2         # on mains power, not battery
git fetch origin && git switch feat/26-answer-generation-format
git pull --ff-only && git status --porcelain    # must be empty
git log --oneline -1            # note the commit; each summary records it
```

**1. Environment: the judge must equal the 2026-11-25 baseline's**

```bash
export PLUMBLINE_LLM=ollama:llama3.1:8b
export PLUMBLINE_EMBEDDINGS=ollama:nomic-embed-text
export PLUMBLINE_JUDGE_LLM=ollama:qwen2.5:7b      # = baseline judge; do not change
export PLUMBLINE_EMBEDDING_DIM=768
unset PLUMBLINE_ABSTAIN_THRESHOLD                 # default 0.3 = baseline
ollama pull llama3.1:8b && ollama pull nomic-embed-text && ollama pull qwen2.5:7b
docker compose up -d db
```

**2. Two runs, two summary files (the summary name derives from `--report`)**

```bash
cd backend
uv run plumbline-eval --connectors pdf,docx --report ../evals/reports/agf-run1.json
uv run plumbline-eval --connectors pdf,docx --report ../evals/reports/agf-run2.json
ls ../evals/reports/agf-run*.summary.json        # exactly two files
```

**3. Check before committing (any mismatch invalidates the comparison)**

```bash
cd ../evals/reports
for f in agf-run1 agf-run2; do python3 -c "
import json,sys
s=json.load(open('$f.summary.json'))
assert s['models']['judge']=='ollama:qwen2.5:7b', s['models']
assert s['models']['llm']=='ollama:llama3.1:8b' and s['models']['embeddings']=='ollama:nomic-embed-text'
assert s['threshold']==0.3 and s['top_k']==5 and s['sample'] is None
print('$f', s['result'], s['git_commit'], s['judge_agreement'])
for n,c in s['connectors'].items(): print(' ',n,c['metrics'],c['latency_ms'])
"; done
```

Both runs must show the same `git_commit`, and exit code 0 on both. Exit 1
(a gate miss) is still evidence: commit it and report FAIL.

**4. Commit the evidence**

```bash
mkdir -p ../baselines/answer-generation-format
cp agf-run1.summary.json agf-run2.summary.json ../baselines/answer-generation-format/
```

Keep `agf-run1.json` and `agf-run2.json` (full reports, gitignored): the
failure-cause table needs their per-question `support_rank`,
`support_score` and `retried`. Then record in this file: the results table
against the baseline, the failure-cause table, the run-to-run spread, p95
latency against 61.0 s / 58.0 s (note it in the PR if much worse), and
`retry_rate` / `retry_rescue_rate` per connector and run. A high
`retry_rate` with a low `retry_rescue_rate` means the prompt still needs
work.
