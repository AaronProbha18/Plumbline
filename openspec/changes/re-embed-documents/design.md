## Context

Since #187, `documents.embedding_model` records the model that made each document's vectors (rows that were NULL get filled on start), and `GET /models/embeddings/status` reports a mismatch. Uploads are refused with `embedding_model_mismatch` while one exists. `chunks.embedding` is `vector(<PLUMBLINE_EMBEDDING_DIM>)`, fixed by migration `0001`, and `chunks.text` holds each passage. `starter_questions.chunk_id` references `chunks(id) ON DELETE CASCADE`. `PgVectorRetriever.retrieve` (`infra/pgvector.py`) ranks every chunk, with an optional collection filter. `jobs.kind` has `CHECK (kind IN ('recheck_all', 'starter_questions'))` (`0009`), and the unique partial index `jobs_one_active_per_kind ON jobs (kind) WHERE state IN ('queued','running')` allows one active job per kind.

## Decisions

### Re-embed in place, one document per transaction

- **Choice**: for each document whose `embedding_model` isn't the configured model, ordered by id: embed its chunks' `text` in batches, then in one transaction `UPDATE chunks SET embedding = … WHERE id = …` for each chunk and `UPDATE documents SET embedding_model = <configured>`. Progress is reported per document.
- **Alternatives**: delete and re-insert chunks (that cascades to `starter_questions`, silently losing them, and changes chunk ids); one transaction for the whole corpus (one failure undoes everything, and the lock is held for minutes).
- **Why**: an interruption leaves each document either fully on A or fully on B, never mixed. A re-run picks up exactly the documents still not on B.
- **ADR**: none (local to this change).

### Which documents the job takes

- **Choice**: the job reads the list of documents to process once each loop round (`WHERE embedding_model IS DISTINCT FROM <configured>`), not as a snapshot in its payload. Uploads are refused while any document is on another model (the existing `embedding_model_mismatch` check), a running re-embed included, so none arrives during a run. A document deleted mid-run disappears from the list; if it goes between being read and its transaction, it updates zero rows and is skipped.
- **Why**: no stale ids, nothing to reconcile.
- **Failures**: a document whose re-embed fails stays as it was, is listed in `failed` and skipped for the rest of the run. After 3 provider errors in a row (connection refused or timed out; a success or any other failure resets the count) the job ends `failed` with the fixed reason "embedding model unreachable" (`JobFailed`), so it never ends `succeeded` with everything failed.
- **ADR**: none.

### Dimension check before anything changes

- **Choice**: when the job is requested, embed one probe string with the configured model, and compare its length with the column's dimension, read from the catalogue (`SELECT atttypmod FROM pg_attribute WHERE attrelid = 'chunks'::regclass AND attname = 'embedding'`; confirmed by test on the real column, with and without rows, so the `vector_dims()` and `format_type` fallbacks are not needed). If the probe can't connect (provider down or timing out) or no model is set, the request returns 503 with `code: embedding_provider_unavailable` and creates no job. Any other probe error stays a 500, so a bug never reads as "provider unavailable". A mismatch returns a 409 with `code: embedding_dimension_mismatch` and the safe message "The configured embedding model makes N-dimension vectors, but the index stores M. Changing the dimension needs a migration." No job row is created.
- **Alternatives**: trust `PLUMBLINE_EMBEDDING_DIM` (it's only read by the migration and may differ from the live column); let the first `UPDATE` fail (partial work, and a confusing error).
- **Why**: refuse before any write, with a message that says what to do.
- **ADR**: ADR 0002 already says a dimension change needs a migration.

### Retrieval reads only the configured model's vectors

- **Choice**: `PgVectorRetriever.retrieve` adds `(d.embedding_model = <configured> OR d.embedding_model IS NULL)` to its `WHERE`, always. A document with no recorded model (left by an upgrade until the app fills it in at start) is taken to be on the configured model, as that fill does, so it is still searched. `model` is a required keyword-only argument of `PgVectorRetriever` and `make_retriever` (`str | None`; `None` means no model is configured and nothing is filtered), so a call site cannot forget it.
- **Alternatives**: filter only while a run is active or unfinished, as asked in triage. That gives the same result whenever it matters. When every document is on the configured model, the filter excludes nothing; whenever some aren't, comparing their vectors with a query embedded by another model ranks by noise. So filtering always is simpler (no job-state check in retrieval) and never worse.
- **Why**: a query vector is only meaningful against vectors from the same model. This is an answer-quality change, measured in the eval plan.
- **ADR**: none.

### An abstention caused by the filter is not an unanswered question

- **Choice**: when answering abstains and documents in scope were left out by the model filter, the reply is "N documents use another embedding model and weren't searched" in place of the abstain message, and `record_answer` skips `unanswered_service.ensure_row` for it. The answer row is still saved. The count comes from a small query in the answering service (documents in scope recorded under another model; a document with no model recorded is searched, so it isn't counted), so the `Retriever` protocol doesn't change.
- **Why**: those questions may well be answerable once the run finishes; logging them would fill the Unanswered page with false entries.
- **ADR**: none.

### Status says what retrieval leaves out

- **Choice**: `GET /models/embeddings/status` adds `pending_documents` (the count not on the configured model; documents with no model recorded count, since re-embedding sets theirs) and the active `re_embed` job's id, if there is one. The mismatch notice uses it: "2 documents are still being re-embedded" during a run, and "2 documents use another embedding model and aren't searched" when no run is active.
- **ADR**: none.

### Job kind and the one-active rule

- **Choice**: migration `0012` drops `jobs_kind_check` and adds it back with `'re_embed'`. The unique partial index is on the `kind` column with no list of values, so it covers `re_embed` with no change. A test submits two re-embed jobs and gets the running one's id back, as Re-check all does. `datamodel/.../jobs.yaml` describes the new kind in the same task.
- **ADR**: none.

### Uploads during a run

- **Choice**: the mismatch check is not relaxed: an upload is refused while any document is on another model, a running re-embed included. Only the message changes when a `re_embed` job is active: "Re-embedding is in progress (3 of 12). Upload again when it finishes." (the job's `done` and `total`; the counts are left out until the job has counted). With no active job the existing message stays. The error keeps `code: embedding_model_mismatch`.
- **Alternatives**: allow uploads while a run is active (an upload could land on the configured model between rounds, but a mixed library would then stay mismatched, and the check's meaning changes).
- **Why**: the person is told why and what to do, and the rule stays the one rule.
- **ADR**: none.

### Entry point (after #212)

- **Choice**: "Re-embed documents" is the action on the embedding-mismatch toast and a button in the sidebar marker's details panel. Both call `POST /documents/re-embed`, which returns the job id, 409 `embedding_dimension_mismatch`, or 503 `embedding_provider_unavailable`. While it runs, the details panel and the marker show "Re-embedding 3 of 12". When it ends, a result toast reports "Re-embedded 12 documents", or the number that failed with "Try again". Polling and resuming follow Re-check all.
- **ADR**: none.

## Interfaces

```python
# POST /documents/re-embed -> 202 {"job_id": "job_..."}  (200 with the running job's id)
#                           | 409 {"detail": "...", "code": "embedding_dimension_mismatch"}
#                           | 503 {"detail": "...", "code": "embedding_provider_unavailable"}
# GET  /models/embeddings/status adds:
class EmbeddingModelStatusResponse(BaseModel):
    ...                           # existing fields unchanged
    pending_documents: int        # documents not on the configured model
    re_embed_job_id: str | None   # the active re_embed job, if any

# job result
{"re_embedded": int, "failed": [str]}   # failed: document public ids
# or state "failed" with error "embedding model unreachable" (3 provider errors in a row)
```

## Data

- Migration `0012`: widen `jobs_kind_check` to `('recheck_all', 'starter_questions', 're_embed')`. Downgrade narrows it back. If `re_embed` rows exist, it fails with the error text "delete re_embed jobs first".
- No column or index change. Vectors are rewritten in place.

## Risks / Open Questions

- Reading the dimension from `atttypmod` is UNVERIFIED; the test on the real column settles it, with the fallbacks above.
- Embedding cost and time scale with the corpus. Local Ollama on 30k chunks may take a long time, so progress is per document and the job can be re-run after an interruption.
- During a run, documents not yet re-embedded aren't searched, so answers can lose sources until the run finishes. The notice says so.
