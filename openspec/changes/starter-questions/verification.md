## Checks Run

Run in this session, in the worktree `plumbline-144` on `feat/144-starter-questions`, against a real Postgres (pgvector) with no database test skipped.

| Command | Result |
| --- | --- |
| `cd backend && uv run ruff check .` | All checks passed |
| `cd backend && uv run ruff format --check .` | 155 files already formatted |
| `cd backend && uv run python -m pytest -q -rs` | **698 passed, 1 skipped.** The skip is `tests/test_models.py:67`, which needs Ollama and `PLUMBLINE_LLM`/`PLUMBLINE_EMBEDDINGS` set; it is unrelated to this change |
| `cd datamodel && uv run python tools/validate.py --model models/plumbline` | 1 domains, 11 tables, 0 errors |
| `cd datamodel && uv run python -m pytest -q -rs tests` | 47 passed, 4 skipped (the skips need `DATAMODEL_TEST_DATABASE_URL` and a host `psql`; they test the drift tool itself, not this schema) |
| Drift check, local (`db-change`): Alembic head (`0009`) in one database, `tools/ddl.py` output (`PLUMBLINE_EMBEDDING_DIM=8`) in another, then `tools/drift.py` | **`no drift`, exit 0.** There is no host `psql`, so a throwaway script in the session scratchpad routed `drift.py`'s `psql` call into the database container with `docker exec`; the repo is unchanged |
| `plumbline-drift` CI job | **Pending CI.** It is not a required check; look for it green on the PR |
| `openspec validate starter-questions` | Change 'starter-questions' is valid |
| `python scripts/check_links.py` | links ok (371 files) |
| Commit hooks (`pre-commit`) | Passed on every commit of this change (each commit was made with the hooks on) |
| Frontend `npm run lint`, `npm run build`, `npm test` | **Not run.** `git diff --name-only origin/main...HEAD -- frontend` lists no file, and `node_modules` is not installed in the worktree |
| `mkdocs build --strict` | **Not run in this session** (`check_links.py` above passed) |

## Scenario Coverage

| Spec scenario | Test |
| --- | --- |
| Starter-questions kind | `test_jobs_api.py::test_a_starter_questions_job_reports_its_kind_and_result` (added during this verification: the first pass found no test reading the kind back through `GET /jobs/{id}`; commit b46f93b) |
| Kinds in step | `test_closed_sets.py::test_check_matches_the_set[jobs-kind]` (CHECK equals `JobKind`); `test_openapi_contract.py::test_openapi_matches_fixture` |
| Questions stored for an indexed document | `test_starter_questions_process.py::test_keeps_questions_that_clear_the_threshold_and_retrieve_their_source`; `::test_document_chunks_and_embeddings_are_unchanged` |
| Upload does not wait | `test_documents_api.py::test_upload_returns_with_the_job_queued_not_finished` |
| Duplicate upload | `test_documents_service.py::test_a_duplicate_upload_submits_nothing`; `test_documents_api.py::test_upload_submits_the_starter_questions_job_for_a_new_document_only` |
| Document uploaded during a run | `test_starter_questions_sweep.py::test_a_document_added_during_the_run_is_processed_before_it_finishes` |
| Untrusted passage tag | `test_starter_questions_service.py::test_bad_lines_are_dropped_and_the_good_one_stays` (tag out of range, copied question, repeats) |
| Retrieval check | `test_starter_questions_process.py::test_keeps_questions_that_clear_the_threshold_and_retrieve_their_source`; `::test_drops_a_question_whose_top_score_is_below_the_threshold`; `::test_drops_a_question_whose_source_chunk_is_not_in_the_top_five` |
| Sample questions are answerable | `test_starter_questions_samples.py::test_every_stored_sample_question_is_answered_with_citations` |
| Zero kept questions | `test_starter_questions_process.py::test_zero_kept_still_writes_the_run_row`; `test_starter_questions_sweep.py::test_a_processed_document_with_zero_questions_is_never_sent_again` |
| Model unreachable | `test_starter_questions_sweep.py::test_a_model_error_fails_the_job_keeps_earlier_documents_and_a_second_sweep_retries_one`; `test_starter_questions_process.py::test_a_model_error_stores_nothing_and_leaves_the_document_unprocessed` |
| Only unprocessed documents | `test_starter_questions_sweep.py::test_sweep_processes_newest_first_and_reports_progress`; the retry in `::test_a_model_error_fails_the_job_...` |
| At most three, from different documents | `test_starter_questions_api.py::test_at_most_three_from_different_documents_newest_first` |
| No questions in scope | `test_starter_questions_api.py::test_empty_when_nothing_is_stored`; byte case `test_response_bytes.py::test_starter_questions_empty` (`{"questions":[]}`); `test_starter_questions_api.py::test_an_empty_scope_value_gives_an_empty_list` |
| Collection scope | `test_starter_questions_api.py::test_collection_scope_returns_only_that_collections_documents`; byte case `test_response_bytes.py::test_starter_questions_all_documents_and_a_collection` |
| Document in two collections | `test_starter_questions_api.py::test_a_document_in_two_collections_serves_both` |
| Title carried | `test_starter_questions_api.py::test_each_question_carries_the_title_and_public_id_and_no_internal_id` |
| Deleted document | `test_starter_questions_api.py::test_a_deleted_document_is_gone`; `test_migrations.py::test_deleting_a_document_removes_its_starter_rows` |
| No internals | `test_starter_questions_samples.py::test_the_job_error_text_holds_no_internals` (job error); the `INTERNALS` assertion on every stored question in `::test_every_stored_sample_question_is_answered_with_citations` |

Also covered, not a spec scenario: a failed `submit` leaves the document for the next sweep (`test_starter_questions_sweep.py::test_a_failed_submit_leaves_the_document_for_the_next_sweep`, `test_documents_service.py::test_a_submit_failure_does_not_fail_the_upload_and_is_logged`).

## Eval Results

`plumbline-eval` is **N/A per eval-plan** (not an answer-quality change: retrieval, the answer prompt, the model and the judge are unchanged). The eval-plan's own measure is one real run, done on the Windows development laptop, not the M1 (see Deviations).

**Run (task 4.2).** Chat model `ollama:qwen2.5:1.5b`, embeddings `ollama:nomic-embed-text`, `PLUMBLINE_ABSTAIN_THRESHOLD=0.3`, `PLUMBLINE_EMBEDDING_DIM=768`, a fresh database at Alembic head `0009` with no documents, then `POST /documents/samples` (4 indexed, 0 failed, 3 chunks each).

- Job `GET /jobs/<id>`: state `succeeded`, `done` 4, `total` 4, `error` null, result **`{"kept": 0, "documents": 4, "generated": 0}`**. It ran from 14:24:47 to 14:26:03 (about 76 seconds).
- Per document (`starter_question_runs`): all four rows `generated` 0, `kept` 0. `starter_questions` holds 0 rows.
- `GET /starter-questions` (all documents): `{"questions":[]}`, status 200.
- `GET /starter-questions?scope=col_01M90Q723G9FX57JARX1GM3SYK` (a collection holding the employee handbook): `{"questions":[]}`, status 200.
- Kept questions to quote: none.

**Pass rule** (succeeded, at most 3 stored per document, every stored question passes the retrieval check by construction, `documents` is 4): met. The share `kept / generated` is 0/0, so it cannot be compared with one in three.

**Why `generated` is 0 (diagnostic, after the run).** The same prompt was replayed on two sample documents and the raw replies parsed with the real `parse_questions`:

| Model | Reply shape | Parsed |
| --- | --- | --- |
| `qwen2.5:1.5b`, handbook | Three numbered questions with **no passage tag** (`1. What is the maximum number of days ... ?`) | 0 |
| `qwen2.5:1.5b`, meeting notes | Three questions with the tag **at the start** of the line (`[1] What is the new launch date ...?`) | 0 |
| `llama3.1:8b`, handbook | Three questions each ending in `[1]`, `[2]`, `[3]` | 3 |
| `llama3.1:8b`, meeting notes | Three questions each ending in a tag | 3 |

The 1.5B model writes sensible questions but does not follow the trailing-tag format, so the parser drops every line by design. `llama3.1:8b` follows it. **Read as a lower bound for this model, not as the feature failing.** The 8B replay is a diagnostic of the prompt and parser only; it did not run the retrieval check, so it says nothing yet about `kept`. #147's manual check with the reference model gives the real kept share.

**Finding for a prompt follow-up (a design decision, not changed here):** the parser accepts only a trailing `[k]`. A leading `[k]` is unambiguous too, and small models produce it. Accepting both would have turned the second 1.5B reply into 3 candidates. This is the user's call.

## Deviations

From design and specs, all recorded earlier in the change or approved by the user:

- **Passage spacing** is `i * n // 4` (design said `round(i * n / 4)`); `design.md` corrected.
- **Repeats within one reply** are dropped (compared case-insensitively, whitespace collapsed); spec and design sentence added.
- **A failing `runner.submit` is logged and swallowed**; the upload still succeeds and the next sweep picks the document up (D1). Not in the original design; added to `design.md` and tested end to end.
- **Backfill:** the first sweep processes documents indexed before this change, because they have no run row. The proposal said "no backfill"; it, `design.md` and the overview now say the first sweep covers them, in the background, and can take a while on a large library on a CPU machine.
- **`starter_question_runs` key:** `id` primary key plus `document_id UNIQUE` (the task text said `document_id` primary key); the data model injects `id`.
- **`schemas.py`** exists now with a docstring only, so the package can join `FEATURE_PACKAGES`; task 3.2 filled it.
- **Document deleted during the model call:** the short transaction locks the row (`FOR SHARE`) and writes nothing if it is gone (not in `design.md`).
- **Task 4.2 ran on the Windows laptop with `qwen2.5:1.5b`**, not on the M1 with the baseline models; the user changed the task text and `eval-plan.md` accordingly.
- **Outside the task text:** the regenerated `tests/fixtures/openapi.json` (the new endpoint and `JobResponse.kind` enum, a deliberate contract change); `test_plumbline_model.py` expected columns; `get_job_runner` overrides in two older test clients; `tests/fake_jobs.py`; one sentence in guide 2.7 and a row in guide 2.1.
- **No endpoint returns the job id after an upload**, so the run read the job from the `jobs` table. The user decided to change nothing (#147 does not need it).

## Verdict

**PASS.** Every check that ran passed (698 backend tests, 47 datamodel tests, ruff, validate, `openspec validate`, link check), the drift check is clean locally, and all 19 spec scenarios map to a test. Two things are not proven by this record: the `plumbline-drift` CI job is **pending CI**, and the question-writing prompt produced **no usable questions on the 1.5B model** (a format-adherence limit, see Eval Results), so the kept share with a capable model is still unmeasured.
