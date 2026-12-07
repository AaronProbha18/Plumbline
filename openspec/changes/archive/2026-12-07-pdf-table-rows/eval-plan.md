## Applicability

Applies: every PDF's section text changes, so chunk boundaries change for every PDF with a table, not only the one q21 uses.

## Dataset

`evals/connectors/pdf/golden.yaml` and its corpus (30 answerable questions plus unanswerable ones). No new cases. The golden set has one question that depends on a table row (q21), so it can show this change helps on one question only. Table questions for the golden set are a separate issue.

## Baseline

#26's two committed PDF runs: `evals/baselines/answer-generation-format/agf-run1.summary.json` and `agf-run2.summary.json` (commit `ff824fc`; Apple M1; judge `ollama:qwen2.5:7b`; threshold 0.3; top-k 5). No new pre-run; answering code is unchanged since (#130 and #131 touched serialisation and types only). The only failing PDF question in both is **q21** ("abstained, source retrieved"). See `verification.md` (2.1).

## Runs

**Post** (task 4.1): One PDF run on the M1 with `qwen2.5:7b`, same settings as the baseline. **Run a second time only if** any of these holds against #26's runs: (a) q21 is not answered with a citation; (b) any other PDF question changes between pass and fail; (c) faithfulness or abstention drops by more than #26's noise floor (0.034): faithfulness under 0.880 (baseline mean 0.914), abstention under 0.966 (baseline 1.0, so one missed unanswerable question counts).

**Why one run is enough:** the noise floor comes from #26's own pair of runs (faithfulness 0.931 / 0.897, correctness 0.967 / 0.967, abstention and hit-rate 1.0 / 1.0), so the run-to-run variation is already measured and a second run is not needed to estimate it. A second run is only a check when the first one leaves a doubt.

No DOCX run: the change touches only the PDF connector. If it turns out to touch shared code (chunking, for example), add one DOCX run, compared with #26's DOCX runs (`agf-run1/2`, M1), not the CPU-host baseline.

## Outcome of the run

One PDF run on the M1 is the evidence (`evals/baselines/pdf-table-rows/run1.summary.json`; details in `verification.md`). The second-run trigger does not apply: q21 still abstaining is the predicted, explained outcome (the `Frame sizes S, M, L` row is on one line in the extracted text, so the parsing fix is right and the remaining failure is the negation question), not noise to separate. No other question flipped and no metric dropped.

**Final code not evaluated end to end.** After this run, the PDF connector gains a strip of `(cid:N)` tokens (pdfplumber emits bullets as literal `(cid:127)`; the control-character strip missed them). The eval is not re-run on that code. Instead, `verification.md` records a before/after text diff of the whole PDF corpus that must show only the `(cid:127)` removals and nothing else, plus the golden key-fact check (30/30) on the fixed text. The next full baseline evaluates the fix as a side effect.

## Run-to-run variation

From the baseline pair: correctness 0.967 / 0.967 (spread 0.000), faithfulness 0.931 / 0.897 (spread 0.034), abstention 1.0 / 1.0, hit-rate 1.0 / 1.0.

## Metrics

| Metric | Baseline (agf-run1 / run2) | Target / Threshold |
| --- | --- | --- |
| PDF q21 | fails both runs | answered with a citation in the post run (and in the second run, if one is made) |
| PDF other questions | pass in both | none that passed now fails; compared question by question, not by totals |
| PDF correctness | 0.967 / 0.967 | not below 0.967 |
| PDF faithfulness | 0.931 / 0.897 | not below 0.897 |
| PDF abstention | 1.0 / 1.0 | not below 1.0 |
| PDF retrieval hit-rate@5 | 1.0 / 1.0 | not below 1.0 |

## Pass Rule

Merge is blocked unless q21 is answered with a citation, no other PDF question regresses (failure lists compared question by question) and the metrics above hold, in the run, and in the second run if the rule above triggers one. If a second run is triggered, no conclusion is drawn until it is done. A single-question effect (0.033) is smaller than the faithfulness noise, so no correctness-rise threshold is used.

**Outcome if q21 still fails:** if q21 still abstains but the extracted text of `trail-ebike-manual` p. 1 shows the `Frame sizes` row with its cells on one line, record "the parsing fix is right; the remaining failure is the negation question (it is a "no" answer)". That is a useful result and not a failed change: a second run then confirms the result is stable. The change merges if nothing else regresses, and the negation failure goes to a separate follow-up.

## How to Run (M1 checklist)

The run is only comparable with #26's if the setup matches it. Run it on the M1.

**Before you start**
1. **Branch and dependencies:** check out `feat/80-pdf-table-rows`, then `uv sync --locked --extra ollama` in `backend/`. Check with `uv run python -c "import pdfplumber"`. Without the sync, the run quietly uses the old environment.
2. **Same models as #26:** `ollama list` shows `llama3.1:8b`, `nomic-embed-text` and `qwen2.5:7b`. Do not pull newer versions of those tags first: a re-pulled tag can be a different model. Compare with the model IDs in `agf-run1.summary.json` (`models`).
3. **Settings** (`.env`) as in #26: `PLUMBLINE_LLM=ollama:llama3.1:8b`, `PLUMBLINE_EMBEDDINGS=ollama:nomic-embed-text`, `PLUMBLINE_JUDGE_LLM=ollama:qwen2.5:7b`, `PLUMBLINE_ABSTAIN_THRESHOLD=0.3`, `PLUMBLINE_EMBEDDING_DIM=768`, `PLUMBLINE_MODEL_BASE_URL=http://localhost:11434` (Ollama runs natively on the Mac for the GPU, not `host.docker.internal`).
4. **Postgres up:** `docker compose up -d db`. The runner makes and drops its own temporary database.
5. **The machine:** plugged in, Low Power Mode off, heavy apps closed, nothing else using Ollama. Change no Ollama setting (such as how long it keeps models loaded) between #26's runs and these, since that alone moves latency.

**Running**
6. From `backend/`, PDF only, each run to its own report **outside the repo** (a second run, if triggered, gets its own file). Flags per `runner.py`: `--connectors`, `--report`, `--sample`, `--no-progress`; confirm with `uv run plumbline-eval --help`.
7. Keep the Mac awake with `caffeinate -i`.
8. If a second run is triggered, run it after the first, never at the same time.

```bash
cd backend
caffeinate -i uv run plumbline-eval --connectors pdf --report ~/plumbline-evals/pdf-run1.json
# only if the second-run rule triggers:
caffeinate -i uv run plumbline-eval --connectors pdf --report ~/plumbline-evals/pdf-run2.json
```

**After each run**
9. Check the summary (`<report>.summary.json`) first. It must show the branch's head commit, judge `qwen2.5:7b`, threshold 0.3, top_k 5 and judge validation passed. If any of those is off, the run does not count.
10. Copy the summary (summaries) to `evals/baselines/pdf-table-rows/` as `run1.summary.json` (and `run2.summary.json`) and commit. Keep the full reports out of git; the q21 check and the question-by-question comparison need them, so hand them over.
11. This is an answer-quality change: under the one-a-day rule, do not merge it on the same day as another one.
