## Decisions

1. **Index names follow the Alembic convention** (`<table>_<meaning>`: `starter_questions_chunk`, `unanswered_questions_resolved_document`). The YAML keeps `{columns: [...]}`; its generated names (`ix_…`) differ by design, and the drift check compares definitions with names stripped (`drift.py` `STRIP`).
2. **Plain `CREATE INDEX`.** `CONCURRENTLY` can't run inside Alembic's transaction, and both tables are small on a single-user install. Stated in the revision's docstring.
3. **No composite foreign key on `starter_questions`.** Enforcing `(document_id, chunk_id)` agreement needs a unique index on `chunks (id, document_id)`, maintained on every ingest, to guard a pair written from one row by one code path. Documented in the YAML instead.
4. **`answers.scope` stays a snapshot** of `{id, name}` (public ids, `collections/service.py`); documented, not migrated.
