Backend first. The frontend tasks (group 3) wait on #212. Add `status:blocked` only once groups 1 and 2 are done and group 3 is all that's left.

## 1. Backend foundation

- [x] 1.1 Migration `0012` widens `jobs_kind_check` to add `re_embed` (downgrade fails with "delete re_embed jobs first" if such rows exist), and the same task updates `datamodel/models/plumbline/domains/rag/tables/jobs.yaml`. `make validate test` in `datamodel/` passes, and a test shows the one-active-per-kind index covers `re_embed`
- [x] 1.2 Dimension probe: embed one string, read the column's dimension (`atttypmod`, confirmed on the real column; no fallback needed), return 409 `embedding_dimension_mismatch` with the migration message on a mismatch and 503 `embedding_provider_unavailable` when the probe fails, with no job row and no writes. Tests for match, mismatch, an empty table and a down provider
- [x] 1.3 The `re_embed` job: per-document transactions updating vectors in place, then `embedding_model`; selects pending documents from the table each round. After 3 provider errors in a row the job ends `failed` ("embedding model unreachable"; a success resets the count). Tests: A to B with starter questions kept, an interrupt and re-run, the upload refusal during a run (with the job's progress in the message), a document deleted mid-run, the streak, the real handler

## 2. Backend behaviour

- [x] 2.1 Retrieval filter on `d.embedding_model = <configured> OR d.embedding_model IS NULL` (`model` a required keyword-only argument); status adds `pending_documents` and `re_embed_job_id`. Tests for a mixed corpus and for the status fields
- [x] 2.2 Filtered abstention: the reply says "N documents use another embedding model and weren't searched", and no unanswered entry is logged. Tests
- [x] 2.3 `POST /documents/re-embed` (202 with the job id, the running job's id if one is active, 409 on dimension mismatch). OpenAPI fixture and `test_response_bytes.py`
- [ ] 2.4 Eval: confirm how `plumbline-eval` indexes its corpus, write `evals/re_embed_harness.py` (index with A, switch to B, stop the job about halfway, run the golden set, finish, run again; reusing the runner's scoring), then direct-B twice (noise margin = larger of the spread and 0.02), mid-run, and re-embedded, against the pass rule in `eval-plan.md`. Results in `eval-report.md` with model names, corpus size and hardware. If the runner already indexes with a given model, drop the harness and say so

## 3. Frontend (waits on #212)

- [ ] 3.1 "Re-embed documents" as the mismatch toast's action and in the sidebar marker's details panel; inline progress ("Re-embedding 3 of 12"); a result toast; the notice wording for pending documents. Tests

## 4. Docs

- [x] 4.1 `docs/run/` (switching embedding models: re-embed instead of delete-and-reupload; the dimension limit) and `docs/architecture/overview.md` (the job, and the retrieval filter). `mkdocs build --strict` and `scripts/check_links.py` pass
