## 1. Data

- [x] 1.1 Revision `0011` (down-revision `0010` if #189 has merged, else `0009`; renumber if needed): `ALTER TABLE documents ADD COLUMN embedding_model text` (NULL), downgrade drops it, no app config read. `documents` YAML gains the column with a description. Tests: column present and NULL for existing rows after upgrade; round trip; drift check.

## 2. Recording and refusal

- [x] 2.1 `core/errors.py`: optional `code` on `PlumblineError`; `EmbeddingModelMismatch(Conflict)` with `code = "embedding_model_mismatch"`, the value in `core/vocab.py`'s closed set. `api/errors.py` adds `code` only when present. Tests: the 409 body; every existing error body byte-identical (response-bytes tests unchanged).
- [x] 2.2 `ingest` takes `embedding_model`, writes it, and checks the mismatch rule (recorded non-NULL models vs configured; empty is fine) before parsing; callers pass `settings.embeddings` (uploads, samples, eval runner). Tests: recorded model; upload refused with both models and both fixes in the detail and nothing stored; samples refused; mixed library refused; empty library accepted; NULL rows ignored; exact-id case.

## 3. Startup fill and status

- [x] 3.1 Lifespan fill after `recover_interrupted` with `STARTUP_DB_WAIT`: one idempotent `UPDATE … WHERE embedding_model IS NULL`, log the count; skipped when no embedding model is configured. Tests: fill and log; second start changes nothing; a later start with another model reports a mismatch; db down → rows stay NULL.
- [x] 3.2 `GET /models/embeddings/status` in `features/system` (query via a `features/documents` service function): `status`, `configured`, `indexed`, `unrecorded`. OpenAPI and response-bytes tests updated for the new endpoint.

## 4. Frontend

- [ ] 4.1 Chat page banner on `mismatch` (models and both fixes; chat usable). Upload screen: a 409 with `code: embedding_model_mismatch` shows both models and what to do, keyed on `code`. Tests for both.

## 5. Docs and verify

- [ ] 5.1 Configuration page (changing the embedding model), troubleshooting (banner, 409, two fixes, exact-id note, link to #200 for re-embedding), architecture overview, and wherever error bodies are documented (the API docs page, and the OpenAPI error schema if it describes the body): one sentence, "some errors carry a stable `code`; branch on it, not on `detail`". `mkdocs build --strict`, `check_links.py`, typos; full backend and frontend suites, ruff, pre-commit; `verification.md`.
