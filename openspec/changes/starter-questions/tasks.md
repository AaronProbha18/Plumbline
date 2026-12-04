## 1. Data

- [x] 1.1 Alembic 0009: `starter_questions` (`document_id` and `chunk_id` FKs `ON DELETE CASCADE`, `question` with a length CHECK, `created_at`) and `starter_question_runs` (`document_id` PK, FK `ON DELETE CASCADE`, `processed_at`, `generated`, `kept`); `jobs_kind_check` gains `starter_questions`. Same task: the two new YAML tables (with the cascading FKs) and `jobs.yaml` in `datamodel/models/plumbline/domains/rag/tables/` (ADR 0004), and `JobKind` in `features/jobs/schemas.py`. Tests: migration up and down; #131's drift test passes with the new kind; deleting a document through SQL (`DELETE FROM documents`, no application code) leaves no rows in either `starter_questions` or `starter_question_runs`.

## 2. Writing questions

- [x] 2.1 `features/starter_questions/service.py`: passage selection (ordinal 0 plus evenly spaced, up to 4) and `parse_questions` (pure). Unit tests: passage picks for 1, 3, 4 and 20 chunks; tags outside the sent numbers dropped; a question copied from a passage dropped; a question over 300 characters dropped (the table's CHECK is a safety net, never what fails a job); untagged and empty lines dropped; at most 3 kept.
- [x] 2.2 The retrieval check and one-document processing in `service.py` with SQL in `repo.py`. Slow work first, outside any transaction: choose passages, call the model, parse, run the retrieval checks. Then one short transaction writes the kept questions and the run row. A failure before that write stores nothing and leaves the document unprocessed. Test: the model call happens with no open transaction (the scripted model asserts `conn.info.transaction_status` is idle). Tests with a scripted model and fake embeddings: kept only when top score clears the threshold and the source chunk is retrieved; zero kept still writes the run row; the document, its chunks and embeddings unchanged (row counts and an embedding compared before and after).
- [ ] 2.3 The sweep handler (newest unprocessed first, re-query until none, result `{documents, generated, kept}`), registered in `api/app.py`. Tests: a document added mid-run is processed before the job finishes; a model error fails the job with `job failed`, leaves that document unprocessed and keeps earlier ones processed; a second sweep retries only the unprocessed one; a processed document with zero questions is never sent to the model again (the scripted model records calls).

## 3. Submit and serve

- [ ] 3.1 `documents.service.upload` and `index_samples` take the `JobRunner` and submit `starter_questions` after an ingest with `created: True`; routes pass `get_job_runner`. Tests: upload returns with the job queued, not finished; a duplicate upload submits nothing; index-samples submits once.
- [ ] 3.2 `GET /starter-questions` (repeatable `scope`) in `features/starter_questions/{routes,schemas}.py`, through `collections_service.resolve_scope`. Tests: at most three, different documents, newest first; collection scope only; a document in two collections serves both; deleted document gone; unknown scope ids give an empty list; no internal ids. Byte cases in `test_response_bytes.py` (empty list `{"questions":[]}`, all documents, a collection); OpenAPI fixture regenerated.
- [ ] 3.3 Sample questions and safe text: with a faked model, index the samples, run the job, then ask each stored question through the chat and assert it is answered with citations; assert the job error text and stored questions match no `core.errors.INTERNALS` pattern.

## 4. Docs and evidence

- [ ] 4.1 `docs/architecture/overview.md` (the job, the endpoint, the two tables) and the `background-jobs` spec's job list. Privacy sentence: on #136's privacy page if it has landed, otherwise as a comment on #136 for its page. `python scripts/check_links.py` passes.
- [ ] 4.2 One real run on the M1 per `eval-plan.md`; record `{documents, generated, kept}` and the share per sample document in `verification.md`.
