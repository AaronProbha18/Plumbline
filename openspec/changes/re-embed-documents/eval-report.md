# Eval report (task 2.4)

**Status: NOT RUN. No numbers exist yet.** The pass rule in `eval-plan.md` is unevaluated.

## What was done

- Confirmed that `plumbline-eval` indexes its own corpus: `_eval_connector` in `backend/src/plumbline/evals/runner.py` calls `ingest(..., settings.embeddings)` into a throwaway database per connector. The two direct-B runs therefore need no harness.
- It cannot index with A and then re-embed, so `evals/re_embed_harness.py` was written. It indexes with A, switches to B, stops the re-embed about halfway, scores the golden set (mid-run), finishes, and scores again (re-embedded). It reuses `score_question` and `aggregate`.
- The harness imports, passes Ruff, and was smoke-tested once with fake models (plumbing only; those numbers mean nothing and are not recorded). It has never run against real models.

## What was not done, and why

- No direct-B runs (twice), no mid-run run, no re-embedded run, no noise margin.
- This machine has no Ollama, no `PLUMBLINE_LLM`, `PLUMBLINE_EMBEDDINGS` or `PLUMBLINE_JUDGE_LLM`, and no provider keys. Nothing was pulled or paid for.
- Model names, corpus size and hardware are therefore unrecorded.
- Mid-run, the harness counts citations from documents not on B (target 0) and the unanswered rows created by asking every question through `chat.service.answer` (target 0).

## How to run

Needs Postgres (`docker compose up -d db`; set `POSTGRES_PORT` and `DATABASE_URL` if 5432 is taken, see AGENTS.md), two embedding models A and B **with the same vector size**, a chat model and a judge model. Names are exactly as `backend/src/plumbline/core/settings.py` reads them; ids are `provider:model`, for example `ollama:...`. For Ollama, also set `PLUMBLINE_MODEL_BASE_URL` if it is not local. Record the model names, the corpus size (documents and chunks per connector) and the hardware in the results below.

```bash
cd backend
uv sync --extra ollama
export DATABASE_URL=postgresql://...            # the dev database server
export PLUMBLINE_LLM=...                        # chat model
export PLUMBLINE_JUDGE_LLM=...                  # judge model
export PLUMBLINE_EMBEDDING_DIM=...              # the vector size of A and B
export PLUMBLINE_EMBEDDINGS=<model B>           # the configured model for every run below

# 1. Direct-B, twice (the runner indexes its corpus with B itself)
uv run plumbline-eval --report ../evals/reports/200-direct-b-1.json
uv run plumbline-eval --report ../evals/reports/200-direct-b-2.json

# 2. Mid-run and re-embedded (index with A, switch to B, stop about halfway, score, finish, score)
uv run python ../evals/re_embed_harness.py --model-a <model A> --reports ../evals/reports/200
```

`--connectors pdf` and `--sample N` work on both commands for a quick check, but a sample is not a gate result.

Outputs: the runner writes `<report>.json` and `<report>.summary.json`; the harness writes `200-<connector>-mid-run.json` and `200-<connector>-re-embedded.json` (metrics, `citations_from_other_model`, and for mid-run `unanswered_from_filter`).

## Noise margin and pass rule

- Noise margin per metric = the larger of the spread between the two direct-B runs and 0.02. Write it here before looking at the re-embedded run.
- The PR is blocked if any metric of the re-embedded run differs from direct-B by more than its margin, if mid-run `citations_from_other_model` is not 0, or if mid-run `unanswered_from_filter` is not 0.

## Results

None yet.
