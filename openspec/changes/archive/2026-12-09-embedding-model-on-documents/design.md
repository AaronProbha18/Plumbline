## Context

Every path that indexes a document goes through `ingest/pipeline.ingest`: uploads, the samples, connectors later, and the eval runner on its own throwaway databases. Errors reach clients through `api/errors.py`, which maps `core.errors` classes to status codes with a `{"detail"}` body.

## Decisions

1. **The check lives in `ingest`**, so no indexing path skips it. It runs before parsing and embedding, so a refused upload stores nothing and costs no model call.
2. **One mismatch rule:** `SELECT DISTINCT embedding_model FROM documents WHERE embedding_model IS NOT NULL`; mismatch when any value differs from the configured id. NULL means unknown: left out, and counted as `unrecorded`. An empty result means no mismatch.
3. **A machine-readable error code.** `PlumblineError` gains an optional class attribute `code` (default `None`); `EmbeddingModelMismatch(Conflict)` sets `code = "embedding_model_mismatch"`. `api/errors.py` adds `"code"` to the body only when the exception has one, so existing error bodies (and their response-bytes tests) are unchanged. The code values form a closed set in `core/vocab.py` (per the closed-sets rule).
4. **The status endpoint** lives in `features/system` (beside `/models/chat/status`), backed by a `features/documents` service function for the query. No model call, so it's cheap enough to load with the chat page.
5. **The startup fill** runs in the lifespan after `recover_interrupted`, on a pool connection with `STARTUP_DB_WAIT`. It's one idempotent `UPDATE … WHERE embedding_model IS NULL`, so concurrent processes are safe. When it's skipped, nothing breaks: the rows are counted as `unrecorded`.
6. **Exact string comparison.** No provider-specific normalisation (not even Ollama's implicit `:latest`): a false banner is visible and harmless; a false match is the silent harm this issue prevents. Documented.
7. **Fixes offered** are the two that exist: set `PLUMBLINE_EMBEDDINGS` back to the indexed model, or delete the documents and upload them again. Re-embedding in place is #200.

## Risks

- Revision numbering collides with #189's `0010`; whichever merges second renumbers and re-runs the drift check.
