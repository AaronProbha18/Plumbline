# Eval report (task 2.4)

**Status: NOT RUN. No numbers exist yet.** The pass rule in `eval-plan.md` is unevaluated.

## What was done

- Confirmed that `plumbline-eval` indexes its own corpus: `_eval_connector` in `backend/src/plumbline/evals/runner.py` calls `ingest(..., settings.embeddings)` into a throwaway database per connector. The two direct-B runs therefore need no harness.
- It cannot index with A and then re-embed, so `evals/re_embed_harness.py` was written. It indexes with A, switches to B, stops the re-embed about halfway, scores the golden set (mid-run), finishes, and scores again (re-embedded). It reuses `score_question` and `aggregate`.
- The harness imports and passes Ruff. It has not been executed against a database or models.

## What was not done, and why

- No direct-B runs (twice), no mid-run run, no re-embedded run, no noise margin.
- This machine has no Ollama, no `PLUMBLINE_LLM`, `PLUMBLINE_EMBEDDINGS` or `PLUMBLINE_JUDGE_LLM`, and no provider keys. Nothing was pulled or paid for.
- Model names, corpus size and hardware are therefore unrecorded.
- The harness counts citations from documents not on B (target 0) but does not check unanswered entries for filter-caused abstentions; that path is covered only by unit tests (`test_chat_service.py`, `test_re_embed.py`).

## To run

Set A and B (same dimension), the chat and judge models and `DATABASE_URL`, then follow "How to Run" in `eval-plan.md`.
