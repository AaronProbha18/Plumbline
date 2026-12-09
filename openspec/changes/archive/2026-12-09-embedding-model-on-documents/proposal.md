Issue: #187

## Why

`documents` and `chunks` don't record which embedding model made their vectors. If `PLUMBLINE_EMBEDDINGS` changes to another model with the same dimension, questions are embedded with the new model and compared with the old vectors, and retrieval silently degrades. The dimension check only catches size changes.

## What Changes

- **Column:** nullable `documents.embedding_model text` (revision `0011`; renumbered by whichever of this and #189 merges second), mirrored in the `documents` YAML. The migration reads no app configuration.
- **Recording:** `ingest/pipeline.ingest` takes a required `embedding_model: str` and writes it. Every caller passes the configured id: uploads, "Try the sample documents", and the eval runner.
- **Mismatch rule** (one rule, used by uploads and the status endpoint): mismatch = any **recorded** model differs from the configured one. NULL rows are unknown and left out. An empty library is never a mismatch. Ids are compared as exact strings (documented: write the id the same way; `nomic-embed-text` and `nomic-embed-text:latest` count as different).
- **Uploads refused on mismatch:** `ingest` raises a `Conflict` carrying the code `embedding_model_mismatch` → HTTP 409. The body is `{"detail": …, "code": "embedding_model_mismatch"}`, where the detail names both models and the two real fixes: switch the setting back, or delete the documents and upload them again. The error map adds `code` only for errors that carry one; existing error bodies are unchanged.
- **Status endpoint:** `GET /models/embeddings/status` → `{status: "ok" | "mismatch", configured, indexed: [distinct recorded models], unrecorded: n}`. A database query only, no model call. `/health` stays a liveness check.
- **Startup fill:** in the lifespan, after `recover_interrupted`, with the same startup database wait: `UPDATE documents SET embedding_model = <configured> WHERE embedding_model IS NULL`, logging the count when it's above 0. Idempotent. Skipped when no embedding model is configured (then there's no check either). If it's skipped because the db was down, the rows stay NULL, are counted as `unrecorded`, and the next start fills them.
- **Frontend:** a chat-page banner when `status` is `mismatch`, naming the indexed and configured models and the two fixes (chat stays usable). The upload screen shows a 409 with `code: embedding_model_mismatch` clearly: both models and what to do, keyed on the code, not on message text.
- **Docs:** the configuration page (changing the embedding model), troubleshooting (the banner and the 409, the two fixes, the exact-id note), and the architecture overview. "Re-index" links to #200 (re-embed job) as not yet available.

## Impact

- Backend: a migration, the `documents` YAML, `ingest/pipeline.py`, its callers (`features/documents`, `evals/runner.py`), `core/errors.py` + `api/errors.py` (optional `code`), `core/vocab.py` (the code as a closed set), `api/app.py` (lifespan), a status route and schema.
- Frontend: the chat page banner and the upload error.
- Public contract: a new endpoint and a new 409 body with `code`. No change to retrieval, ranking, prompts or answers. Answer quality: No. `db-change`.
