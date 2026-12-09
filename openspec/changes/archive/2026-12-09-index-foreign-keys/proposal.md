Issue: #189

## Why

Two foreign keys have no supporting index, so deleting the referenced row scans the referencing table: `starter_questions.chunk_id` (chunk deletes cascade through it) and `unanswered_questions.resolved_document_id` (`ON DELETE SET NULL`). Both tables are tiny today, so the fix costs nothing now.

## What Changes

- Alembic revision `0010`: `CREATE INDEX starter_questions_chunk ON starter_questions (chunk_id)` and `CREATE INDEX unanswered_questions_resolved_document ON unanswered_questions (resolved_document_id)`, named like the existing `starter_questions_document`. Plain `CREATE INDEX`, not `CONCURRENTLY`: Alembic runs in a transaction, and both tables are small on a single-user install. The downgrade drops both.
- `datamodel/models/plumbline/`: `{columns: [chunk_id]}` on `starter_questions`, and `{columns: [resolved_document_id]}` on `unanswered_questions`. The YAML generator names them `ix_<table>_<columns>`; `datamodel/tools/drift.py` strips index names and compares definitions, so the drift check doesn't depend on the names.
- Two documentation sentences in the YAML, no migration:
  - `starter_questions`: `document_id` is denormalised from `chunk_id`; the sweep writes both from the same chunk row. A composite foreign key was considered and rejected: it needs `UNIQUE (id, document_id)` on `chunks`, an extra index maintained on every ingest.
  - `answers.scope`: a snapshot; its ids may name collections deleted since, and nothing resolves them.

## Impact

- `backend/migrations/versions/0010_index_foreign_keys.py`, `datamodel/models/plumbline/domains/rag/tables/{starter_questions,unanswered_questions,answers}.yaml`, one backend test.
- No read or write path changes. Answer quality: No. `db-change`.
