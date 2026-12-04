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

## Results

Both runs on the reference M1 (macOS arm64), commit `ff824fc`, models and
threshold as the baseline (`ollama:llama3.1:8b`, `ollama:nomic-embed-text`,
judge `ollama:qwen2.5:7b`, threshold 0.3, top_k 5, no sampling). Judge
agreement 1.0 (correctness) and 0.9 (faithfulness) in both. Evidence:
`evals/baselines/answer-generation-format/agf-run{1,2}.summary.json`.
**Pass rule met in both runs (both PASS, exit 0).**

| Metric | Baseline docx / pdf | Run 1 docx / pdf | Run 2 docx / pdf | Spread docx / pdf |
| --- | --- | --- | --- | --- |
| Correctness (gate >= 0.80) | 0.767 / 0.700 | 0.867 / 0.967 | 0.900 / 0.967 | 0.033 / 0.000 |
| Faithfulness (gate >= 0.80) | 0.897 / 0.875 | 0.931 / 0.931 | 0.931 / 0.897 | 0.000 / 0.034 |
| Abstention (gate >= 0.80) | 1.000 / 1.000 | 0.900 / 1.000 | 0.900 / 1.000 | 0.000 / 0.000 |
| Hit-rate@5 | 0.967 / 1.000 | 0.967 / 1.000 | 0.967 / 1.000 | 0 / 0 |
| Latency p95 (s) | 61.0 / 58.0 | 60.0 / 48.6 | 44.5 / 73.3 | 15.5 / 24.7 |
| `retry_rate` | n/a | 0.025 / 0.000 | 0.025 / 0.000 | |
| `retry_rescue_rate` | n/a | 0.0 / null | 0.0 / null | |

Reading:
- Correctness rose 0.10 to 0.27 in both runs. Run-to-run spread is at most 0.034 (one question), so the gain is well outside the noise.
- The retry did almost none of the work: 1 of 40 docx questions retried in each run (not rescued, still abstained), none on pdf. The lift comes from the answer-first prompt and temperature 0, not the retry. Retrieval is unchanged (hit-rate identical).
- Docx abstention fell from 1.000 to 0.900 in both runs because of one question, docx `q31` ("How long does standard shipping take?", unanswerable). It is the same question in both runs, and it is not the one that retried (the retried question was `q40`, unanswerable, which abstained correctly after the retry). `q31` was answered on the first reply, with no retry: "Standard shipping takes 5 to 7 business days [c1]." The cited chunk is the refund-timing table in the returns policy ("Card online: 5 to 7 business days"), which is about refunds, not shipping; the judge marked it unfaithful. The baseline abstained on it. The new prompt (answer-first, worked example) and temperature 0 changed together, so this run cannot say which of the two caused it. Both runs show the same answer, consistent with temperature 0 making it repeatable. UNVERIFIED: the prompt as the cause; isolating it needs a run with one change at a time.
- p95 latency, as measured: docx 60.0 / 44.5 s and pdf 48.6 / 73.3 s (runs 1 / 2) against the baseline's 61.0 / 58.0 s. No retries happened on pdf, so the pdf difference is not retry cost. Two runs are too few to say more.

### Failure causes

Answerable questions not answered correctly, from the full reports (baseline: the 7.4 table in `design.md`). `support_rank` / `support_score` are the supporting chunk's retrieval position and similarity.

| Cause | Baseline docx / pdf | Run 1 docx / pdf | Run 2 docx / pdf |
| --- | --- | --- | --- |
| Abstained with the source retrieved | 0 / 6 | 1 / 1 | 1 / 1 |
| Citation-only reply | 4 / 1 | 0 / 0 | 0 / 0 |
| Wrong or unsupported | 2 / 2 | 2 / 0 | 1 / 0 |
| Abstained, retrieval missed | 1 / 0 | 1 / 0 | 1 / 0 |

| Question | Cause | support_rank | support_score | Runs |
| --- | --- | --- | --- | --- |
| docx q20 | abstained, source retrieved | 5 | 0.633 | 1, 2 |
| docx q21 | abstained, retrieval missed | null | null | 1, 2 |
| docx q27 | wrong or unsupported | 1 | 0.889 | 1 only (correct in run 2) |
| docx q28 | wrong or unsupported | 1 | 0.696 | 1, 2 |
| pdf q21 | abstained, source retrieved | 1 | 0.655 | 1, 2 |

- Citation-only replies are gone (5 in the baseline, 0 in both runs), and the six pdf abstentions with the source retrieved fell to one. These two causes were the target of this change.
- The remaining misses are stable across runs except docx `q27`, the only question that differs between the runs on either connector; it accounts for the docx correctness spread.
- The model was called for all 40 questions on both connectors in both runs. The one retry in each docx run was `q40` (see above).

### Decision: keep the retry

It ran on 1 of 40 docx questions per run: `q40`, unanswerable, which abstained correctly after the retry (a good outcome that `retry_rescue_rate`, counting only "retried, then answered", scores as 0). With `llama3.1:8b` the prompt does the work. Kept as insurance for weaker models (e.g. the `qwen2.5:1.5b` dev model). Follow-up: measure `retry_rate` and `retry_rescue_rate` on a small model; record whether each retried question ended correctly, not only whether it was answered (#142); remove the retry only if it never changes an outcome.
