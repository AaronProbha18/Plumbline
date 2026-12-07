## Checks Run

Run in this session on the final code (worktree `plumbline-144`, branch `feat/144-starter-questions`, HEAD `d8fef42`), against a real Postgres (pgvector) with no database test skipped.

| Command | Result |
| --- | --- |
| `cd backend && uv run ruff check .` | All checks passed |
| `cd backend && uv run ruff format --check .` | 155 files already formatted |
| `cd backend && uv run python -m pytest -q -rs` | **752 passed, 1 skipped.** The skip is `tests/test_models.py:67`, which needs Ollama and `PLUMBLINE_LLM`/`PLUMBLINE_EMBEDDINGS` set; it is unrelated to this change |
| `cd datamodel && uv run python tools/validate.py --model models/plumbline` | 1 domains, 11 tables, 0 errors |
| `cd datamodel && uv run python -m pytest -q -rs tests` | 47 passed, 4 skipped (the skips need `DATAMODEL_TEST_DATABASE_URL` and a host `psql`; they test the drift tool itself, not this schema) |
| Drift check, local (`db-change`): Alembic head (`0009`) in one database, `tools/ddl.py` output (`PLUMBLINE_EMBEDDING_DIM=8`) in another, then `tools/drift.py` | **`no drift`, exit 0.** There is no host `psql`, so a throwaway script in the session scratchpad routed `drift.py`'s `psql` call into the database container with `docker exec`; the repo is unchanged |
| `plumbline-drift` CI job | **Pending CI.** It is not a required check; look for it green on the PR |
| `openspec validate starter-questions` | Change 'starter-questions' is valid |
| `python scripts/check_links.py` | links ok (372 files) |
| Commit hooks (`pre-commit`) | Passed on every commit of this change (each commit was made with the hooks on) |
| Frontend `npm run lint`, `npm run build`, `npm test` | **Not run.** `git diff --name-only origin/main...HEAD -- frontend` lists no file, and `node_modules` is not installed in the worktree |
| `mkdocs build --strict` | **Not run in this session** (`check_links.py` above passed) |
| `plumbline-eval` | **Not run.** The retrieval, answer prompt, chunking and threshold are unchanged, and the `top_k` value is unchanged (5). See Deviations for the `top_k` constant |

## Scenario Coverage

| Spec scenario | Test |
| --- | --- |
| Starter-questions kind | `test_jobs_api.py::test_a_starter_questions_job_reports_its_kind_and_result` |
| Kinds in step | `test_closed_sets.py::test_check_matches_the_set[jobs-kind]` (CHECK equals `JobKind`); `test_openapi_contract.py::test_openapi_matches_fixture` |
| Questions stored for an indexed document | `test_starter_questions_process.py::test_keeps_questions_that_clear_the_threshold_and_retrieve_their_source`; `::test_document_chunks_and_embeddings_are_unchanged` |
| Upload does not wait | `test_documents_api.py::test_upload_returns_with_the_job_queued_not_finished` |
| Duplicate upload | `test_documents_service.py::test_a_duplicate_upload_submits_nothing`; `test_documents_api.py::test_upload_submits_the_starter_questions_job_for_a_new_document_only` |
| Document uploaded during a run | `test_starter_questions_sweep.py::test_a_document_added_during_the_run_is_processed_before_it_finishes`; `::test_a_document_uploaded_while_another_fails_is_still_picked_up` |
| Untrusted passage tag | `test_starter_questions_service.py::test_bad_lines_are_dropped_and_the_good_one_stays` (tag out of range, copied question, repeats) |
| Passage tag at either end of a line | `test_starter_questions_service.py::test_a_leading_tag_is_accepted_like_a_trailing_one`; `::test_bullets_and_numbering_are_stripped_before_a_leading_tag`; `::test_leading_tag_rules_match_trailing_ones_and_mixed_tags_drop`; `::test_a_repeat_is_dropped_whichever_end_the_tag_sits` |
| Retrieval check | `test_starter_questions_process.py::test_keeps_questions_that_clear_the_threshold_and_retrieve_their_source`; `::test_drops_a_question_whose_top_score_is_below_the_threshold`; `::test_drops_a_question_whose_source_chunk_is_not_in_the_top_five`; `::test_the_retrieval_check_uses_the_top_k_it_is_given` |
| Sample questions are answerable | `test_starter_questions_samples.py::test_every_stored_sample_question_is_answered_with_citations` |
| Zero kept questions | `test_starter_questions_process.py::test_zero_kept_still_writes_the_run_row`; `test_starter_questions_sweep.py::test_a_processed_document_with_zero_questions_is_never_sent_again` |
| Model unreachable | `test_starter_questions_sweep.py::test_an_unreachable_model_fails_the_job_and_burns_no_attempt` (parametrized over `ConnectionError`, `ConnectionRefusedError`, `ConnectionResetError`, `httpx.ConnectError`, `httpx.ConnectTimeout`); `::test_an_unreachable_embeddings_server_fails_the_job_and_burns_no_attempt`; `::test_an_unreachable_model_fails_the_job_keeps_earlier_documents_and_a_second_sweep_retries_one` |
| One document keeps failing | `test_starter_questions_sweep.py::test_a_failing_document_does_not_block_older_ones_and_the_job_succeeds`; `::test_any_other_error_counts_against_the_document`; `::test_a_read_timeout_on_one_document_does_not_stop_the_job`; `::test_one_sweep_attempts_a_document_at_most_once` |
| Skipped after three failed attempts | `test_starter_questions_sweep.py::test_a_document_is_skipped_after_three_failed_attempts_across_sweeps`; `::test_a_document_that_always_times_out_is_skipped_after_three_attempts` |
| A failed attempt, then a success | `test_starter_questions_sweep.py::test_a_failed_attempt_then_a_success_stores_the_questions_and_marks_it_processed` |
| Only unprocessed documents | `test_starter_questions_sweep.py::test_sweep_processes_newest_first_and_reports_progress`; the retry in `::test_an_unreachable_model_fails_the_job_keeps_earlier_documents_and_a_second_sweep_retries_one` |
| At most three, from different documents | `test_starter_questions_api.py::test_at_most_three_from_different_documents_newest_first` |
| No questions in scope | `test_starter_questions_api.py::test_empty_when_nothing_is_stored`; byte case `test_response_bytes.py::test_starter_questions_empty` (`{"questions":[]}`); `test_starter_questions_api.py::test_an_empty_scope_value_gives_an_empty_list` |
| Collection scope | `test_starter_questions_api.py::test_collection_scope_returns_only_that_collections_documents`; byte case `test_response_bytes.py::test_starter_questions_all_documents_and_a_collection` |
| Document in two collections | `test_starter_questions_api.py::test_a_document_in_two_collections_serves_both` |
| Title carried | `test_starter_questions_api.py::test_each_question_carries_the_title_and_public_id_and_no_internal_id` |
| Deleted document | `test_starter_questions_api.py::test_a_deleted_document_is_gone`; `test_migrations.py::test_deleting_a_document_removes_its_starter_rows` |
| No internals | `test_starter_questions_samples.py::test_the_job_error_text_holds_no_internals` (job error); the `INTERNALS` assertion on every stored question in `::test_every_stored_sample_question_is_answered_with_citations`; `test_starter_questions_process.py::test_a_reply_parsing_to_zero_logs_only_its_length_and_the_drop_counts` (the log holds no reply text) |

Also covered, not a spec scenario: a failed `submit` leaves the document for the next sweep (`test_starter_questions_sweep.py::test_a_failed_submit_leaves_the_document_for_the_next_sweep`, `test_documents_service.py::test_a_submit_failure_does_not_fail_the_upload_and_is_logged`); one `DEFAULT_TOP_K` for `retrieve`, the graph and the eval runner (`test_retrieval.py::test_one_default_top_k_serves_retrieve_the_graph_and_the_eval_runner`, `test_graph.py::test_the_graph_retrieves_with_default_top_k_unless_told_otherwise`, `test_starter_questions_service.py::test_the_app_gives_the_sweep_answerings_top_k`); the zero-parse log (`test_starter_questions_process.py::test_an_empty_reply_logs_length_zero`, `::test_a_reply_with_a_parsed_question_logs_nothing_from_this_path`).

## Eval Results

`plumbline-eval` is **N/A per eval-plan** (not an answer-quality change). The eval-plan's own measure is one real run, done on the Windows development laptop, not the M1 (see Deviations), with chat model `ollama:qwen2.5:1.5b`, embeddings `ollama:nomic-embed-text`, `PLUMBLINE_ABSTAIN_THRESHOLD=0.3`, `PLUMBLINE_EMBEDDING_DIM=768`, a fresh database at Alembic head `0009`, then `POST /documents/samples` (4 indexed, 0 failed, 3 chunks each), the app running from the Docker image built from this branch.

**Run of record (task 4.2), final code except the diagnostic log line.** Job `GET /jobs/job_01M97VQS3TXE1052KPTEXPC9FZ`: state `succeeded`, `done` 4, `total` 4, `error` null, result **`{"kept": 6, "documents": 4, "generated": 6}`**, from 09:00:43 to 09:04:20 (about 3 minutes 37 seconds).

| Document | generated | kept | failed_attempts |
| --- | --- | --- | --- |
| Lumen Ridge Outfitters Returns Policy | 3 | 3 | 0 |
| Lumen Ridge Trail E-Bike Owner Manual | 3 | 3 | 0 |
| Leadership Meeting Notes, Q3 2026 | 0 | 0 | 0 |
| Lumen Ridge Outfitters Employee Handbook | 0 | 0 | 0 |

Kept questions (all six, as stored):
- Returns Policy: "What is the general return window for most items in Lumen Ridge Outfitters?"; "What are the exceptions to the return policy in Lumen Ridge Outfitters?"; "How long is the warranty period for the Trail E-Bike?"
- E-Bike Manual: "What is the maximum rider weight limit for the Lumen Ridge Trail E-Bike?"; "How long does it take to fully charge the battery using the supplied charger?"; "What is the recommended tire pressure range for the Lumen Ridge Trail E-Bike?"

`GET /starter-questions` as returned (one call each; the question per document is random):
- All documents, 200: `{"questions":[{"question":"How long does it take to fully charge the battery using the supplied charger?","document_id":"doc_01M97VQS335PFPSSP3NCZ7A4B6","document_title":"Lumen Ridge Trail E-Bike Owner Manual"},{"question":"How long is the warranty period for the Trail E-Bike?","document_id":"doc_01M97VQP4QFPD56TVS8PNFD76J","document_title":"Lumen Ridge Outfitters Returns Policy"}]}` (two questions from two different documents).
- A collection holding the E-Bike manual, 200: `{"questions":[{"question":"How long does it take to fully charge the battery using the supplied charger?","document_id":"doc_01M97VQS335PFPSSP3NCZ7A4B6","document_title":"Lumen Ridge Trail E-Bike Owner Manual"}]}` (one of its three).
- A collection holding only the Handbook, 200: `{"questions":[]}`.

**Pass rule** (succeeded, at most 3 stored per document, every stored question passes the retrieval check by construction, `documents` is 4): met. `kept / generated` is 6/6, above one in three. This is a small sample (six questions on two documents) from a deliberately weak model, so it shows the pipeline works, not a rate.

**History: the first run, before the parser fix.** The same setup on the earlier code (parser accepted only a trailing tag) gave `{"documents": 4, "generated": 0, "kept": 0}` and empty responses. The replayed replies showed `qwen2.5:1.5b` putting the tag first (`[1] What is ...?`) or omitting it. That led to the parser change (tag at the start or the end). A diagnostic replay of `llama3.1:8b` on two documents followed the trailing-tag format and parsed 3 questions each; it did not run the retrieval check.

**Handbook, 0 questions: a known lower bound for this model.** `qwen2.5:1.5b` ignores the tag instruction for this document and answers with plain numbered lines (`1. What is the maximum number of days ...`) in every call, so the parser (which needs one `[k]`) drops all three. #147's manual check with `llama3.1:8b` will show whether the reference model does better; if it does not, the prompt needs its own issue.

**Meeting Notes, 0 questions in the run of record: not reproduced, cause not determined.** What is known: the call returned (the document has `failed_attempts` 0, so no error was raised) and its reply parsed to nothing. What was ruled out, each with a call from this session:
- *Temperature:* the job gets its model from `get_llm`, then `_chat_model`, then `models.chat_model(settings)`, the same temperature-0 factory as answering.
- *Different prompt:* the prompt built with the job's own functions is byte-identical to the replay's for all four documents.
- *Non-determinism:* three calls with that prompt gave identical replies on the host and in the app container, and the job's call order (newest first), run twice, gave the same parse for every document (Meeting Notes 3, Handbook 0).
- *The job's code path:* re-running the real handler (`_starter_questions_handler`) in the container on a reset table gave `{"documents": 4, "generated": 9, "kept": 9}`, with Meeting Notes at 3 and Handbook at 0.

The first job took 3 minutes 37 seconds against about 22 seconds for the re-run, which fits a cold model load, and an empty or cut-off reply while loading would explain a zero; no evidence in hand shows that, because the job did not keep the raw reply. To make the next zero explain itself, `process_document` now logs a warning with the reply length, the non-empty line count and the drop counts at each step (never text) whenever a reply parses to zero questions (`d8fef42`).

## Deviations

From design and specs, all recorded earlier in the change or approved by the user:

- **Passage spacing** is `i * n // 4` (design said `round(i * n / 4)`); `design.md` corrected.
- **Parser:** accepts exactly one tag at the start or the end of a line; drops a repeat of an earlier question in the same reply (compared case-insensitively, whitespace collapsed). Spec and design updated.
- **A failing `runner.submit` is logged and swallowed** (`log.exception`); the upload still succeeds and the next sweep picks the document up. Added to `design.md` and tested end to end.
- **Failure handling (added after the first verification, before merge):** `starter_question_runs` gains `failed_attempts`; `processed_at` is nullable with no default, `generated` and `kept` default to 0, and two CHECKs hold (`failed_attempts` between 0 and 3; `processed_at IS NOT NULL OR failed_attempts < 3`). Migration `0009` was edited in place because it is unmerged. One failing document no longer fails the job: it is counted, the sweep moves on, each document is attempted at most once per sweep, and after three failed attempts it counts as processed. The job's result keys are unchanged (`documents` counts documents attempted).
- **What stops the job:** only a connection error (builtin `ConnectionError`, `httpx.ConnectError`, `httpx.ConnectTimeout`) stops the job and burns no attempt. A `ReadTimeout` and any other error count against the document. Probed for the real stack: the chat client raises `httpx.ConnectError` and the embeddings client a builtin `ConnectionError` raised from an `httpx.ConnectError`, for a stopped container and for a closed port alike. Risk noted: through `httpx`, a reset mid-response surfaces as `ReadError` or `RemoteProtocolError`, which count against the document; `PoolTimeout` also counts against the document. What the `ollama` client re-raises in a mid-response reset is unverified.
- **One `top_k`:** `retrieval.DEFAULT_TOP_K = 5` is defined once; `retrieve`, `build_graph`, `evals.runner.run` and the starter-question check all use it (`api/app.py` injects it into the sweep). The value did not change and answering is unchanged, so no eval was run; `graph.DEFAULT_TOP_K` still resolves as an import. Recorded outputs under `tests/fixtures/quality/` and `evals/baselines/` still contain `"top_k": 5` as data.
- **Backfill:** the first sweep processes documents indexed before this change, because they have no run row. The proposal, `design.md` and the overview say so, and that on a large library on a CPU machine the first sweep can take a while.
- **`starter_question_runs` key:** `id` primary key plus `document_id UNIQUE` (the task text said `document_id` primary key); the data model injects `id`.
- **`schemas.py`** exists with the response model; it started as a docstring so the package could join `FEATURE_PACKAGES`.
- **Document deleted during the model call:** the short transaction locks the row (`FOR SHARE`) and writes nothing if it is gone (not in `design.md`).
- **Task 4.2 ran on the Windows laptop with `qwen2.5:1.5b`**, not on the M1 with the baseline models; the user changed the task text and `eval-plan.md` accordingly.
- **Outside the task text:** the regenerated `tests/fixtures/openapi.json` (the new endpoint and `JobResponse.kind` enum, a deliberate contract change); `test_plumbline_model.py` expected columns; `get_job_runner` overrides in two older test clients; `tests/fake_jobs.py`; one sentence in guide 2.7 and a row in guide 2.1.
- **No endpoint returns the job id after an upload**, so the run read the job from the `jobs` table. The user decided to change nothing (#147 does not need it).

## Verdict

**PASS.** Every check that ran passed, the drift check is clean locally, and all 23 spec scenarios map to a test. Three things are not proven by this record: the `plumbline-drift` CI job is **pending CI**; the Meeting Notes zero in the run of record is **not reproduced and its cause is not determined** (a diagnostic log now covers the next one); and the question-writing prompt gave nothing on one of four documents with the 1.5B model (it ignores the tag format), so the kept share with the reference model is still unmeasured.
