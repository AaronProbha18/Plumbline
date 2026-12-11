## Checks Run

Run in this session on `feat/200-re-embed` (HEAD `3c71823`; the review fixes came after the first run, so the backend, docs and link checks were re-run on it), against the compose database `plumbline200-db-1` on port 5493.

| Command | Result |
| --- | --- |
| `uv run ruff check .` (backend) | PASS, "All checks passed" |
| `uv run ruff format --check .` (backend) | PASS, 170 files formatted |
| `uv run python -m pytest -n auto -q` (backend) | PASS, 945 passed, 1 skipped |
| `uv run python tools/validate.py --model models/plumbline` (datamodel) | PASS, 11 tables, 0 errors |
| `uv run python -m pytest -q -rs tests` (datamodel) | PASS, 47 passed, 4 skipped (drift and Postgres tests need `psql` / `DATAMODEL_TEST_DATABASE_URL`) |
| Drift check (see below) | PASS, "no drift" |
| `openspec validate re-embed-documents` | PASS, valid |
| `mkdocs build --strict` | PASS |
| `python scripts/check_links.py` | PASS, "links ok (477 files)" |
| Type check | NOT RUN: the repo has no mypy or pyright configured |
| Frontend lint, build, test | NOT RUN: `frontend/` is untouched (group 3 waits on #212) |
| GitHub `plumbline-drift` and datamodel CI jobs | PENDING CI |

Drift check, run through `docker exec` because `psql` is not installed locally:
1. `docker exec plumbline200-db-1 psql -U plumbline -d postgres -c "CREATE DATABASE alembic" -c "CREATE DATABASE generated"`
2. `PLUMBLINE_EMBEDDING_DIM=8 DATABASE_URL=postgresql://plumbline:plumbline@127.0.0.1:5493/alembic uv run alembic upgrade head` (ran `0011 -> 0012`)
3. `PLUMBLINE_EMBEDDING_DIM=8 PYTHONPATH=tools uv run python tools/ddl.py --model models/plumbline`, then loaded `schema.sql` into `generated` with `docker exec -i ... psql -v ON_ERROR_STOP=1`
4. `drift.py` (through a wrapper that points its `psql` calls at `docker exec`) on `alembic` vs `generated`: `no drift`, exit 0.

Known flake: `test_job_lifespan::test_a_timed_out_fill_leaves_the_rows_null_and_the_next_start_fills_them` is timing-flaky under `-n auto` (failed in 2 of 4 parallel runs earlier in this change; passes alone). It passed in the run above. Not caused by this change.

## Scenario Coverage

| Spec scenario | Test |
| --- | --- |
| embedding-model-tracking: Mixed corpus | `test_retrieval.py::test_only_documents_on_the_configured_model_are_ranked`, `test_re_embed.py::test_documents_left_out_are_counted_in_scope` |
| embedding-model-tracking: Upgrade with documents that have no model recorded | `test_retrieval.py::test_documents_with_no_model_recorded_are_still_searched` |
| embedding-model-tracking: Abstains because documents were left out | `test_re_embed.py::test_an_abstention_for_left_out_documents_saves_the_answer_not_an_unanswered_row`, `test_a_plain_abstention_is_still_unanswered` |
| re-embedding: Model A to model B | `test_re_embed.py::test_a_to_b_updates_vectors_in_place_and_keeps_starter_questions`, `test_the_real_handler_re_embeds_a_small_corpus` |
| re-embedding: Interrupted | `test_re_embed.py::test_an_interrupt_leaves_each_document_whole_and_a_rerun_takes_the_rest`, `test_a_failure_mid_document_rolls_the_whole_document_back` |
| re-embedding: Upload during a run | `test_re_embed.py::test_an_upload_during_a_run_is_refused_with_the_progress`, `test_the_refusal_before_the_job_has_counted_leaves_out_the_numbers`, `test_the_refusal_with_no_job_keeps_the_switch_back_or_delete_message` |
| re-embedding: One at a time | `test_re_embed.py::test_post_re_embed_while_running_is_200_with_the_same_job`, `test_migrations.py::test_one_active_job_per_kind_covers_re_embed` |
| re-embedding: Different dimension | `test_re_embed.py::test_a_different_dimension_is_refused_and_changes_nothing`, `test_post_re_embed_with_another_dimension_is_409_and_creates_no_job`, `test_post_re_embed_with_another_dimension_carries_its_code` |
| re-embedding: Provider down | `test_re_embed.py::test_a_probe_failure_is_a_503_error_and_submits_nothing`, `test_post_re_embed_with_the_provider_down_is_503_with_its_code` |
| re-embedding: Provider goes away mid-run | `test_re_embed.py::test_three_provider_errors_in_a_row_fail_the_job`, `test_a_success_resets_the_provider_error_streak`, `test_a_one_off_failure_between_provider_errors_resets_the_streak` |
| re-embedding: Start and follow a run | `test_re_embed.py::test_post_re_embed_is_202_and_the_job_re_embeds_the_documents`, `test_documents_api.py::test_embedding_status_reports_the_active_re_embed_job` |

Mapped by test name and by the test bodies the implementing agent described; I did not re-read every assertion. All 11 scenarios have at least one test.

## Eval Results

NOT RUN. `eval-plan.md` applies (answer-quality-change). This machine has no Ollama and none of `PLUMBLINE_LLM`, `PLUMBLINE_EMBEDDINGS`, `PLUMBLINE_JUDGE_LLM`, so none of the runs happened:

| Run | Status |
| --- | --- |
| Direct-B, twice (noise margin) | NOT RUN |
| Re-embedded (A to B) vs direct-B, every golden-set metric | NOT RUN |
| Mid-run: citations from model-A chunks (target 0) | NOT RUN |
| Mid-run: unanswered entries from filter abstentions (target 0) | NOT RUN |

`evals/re_embed_harness.py` exists but has only been smoke-tested once with fake models, which proves plumbing and no numbers. The owner runs the eval where models are available; the exact commands and variables are in `eval-report.md` under "How to run". No `.summary.json` baseline was written. **This blocks the PR** under the eval-plan pass rule.

## Deviations

- Task 2.4 (eval) is unticked and task 3.1 (frontend) is out of scope: it waits on #212. `rag-verify` normally stops on unchecked boxes; this run went ahead at the user's instruction, with the eval recorded as blocking.
- Design changes made after review, all folded into `design.md` and the specs: NULL-model documents stay searchable; two new error codes (`embedding_dimension_mismatch`, `embedding_provider_unavailable`); three provider errors in a row fail the job; uploads are refused during a run with a message that carries the progress.
- Commits `e374308` (1.1) and `c2f8e1c` (2.1) each leave a failing test that a later commit fixes; the PR is squash-merged.
- The repo has no type checker, so "a forgotten `model` argument fails type-checking" is enforced only as a `TypeError` at call time.
- The 64-text embed batch size is UNVERIFIED against any provider limit.

## Verdict

FAIL: eval pending. All runnable checks pass and every scenario has a test, but the eval (task 2.4) has not run, so the eval-plan pass rule is unevaluated and blocks merge. Task 3.1 (frontend) is also open, waiting on #212. Next: the owner runs the eval where models are available (commands in `eval-report.md`), ticks 2.4 and re-verifies; 3.1 follows once #212 merges.

Review (`rag-review`): APPROVE, 0 blocking. Its non-blocking findings were applied in `3c71823`, except `get_left_out` (kept as designed) and the harness's private imports (kept on purpose, now commented). The drift check was not re-run after `3c71823`: it changed no schema.
