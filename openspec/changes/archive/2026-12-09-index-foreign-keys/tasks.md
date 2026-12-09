## 1. Migration and model

- [x] 1.1 Revision `0010_index_foreign_keys.py` (down-revision `0009`): `CREATE INDEX starter_questions_chunk ON starter_questions (chunk_id)` and `CREATE INDEX unanswered_questions_resolved_document ON unanswered_questions (resolved_document_id)`; the downgrade drops both; the docstring says why not `CONCURRENTLY`. In `datamodel/models/plumbline/domains/rag/tables/`: add the two `{columns: [...]}` index entries, the `starter_questions` note (document_id is denormalised from chunk_id; composite foreign key rejected and why) and the `answers.scope` snapshot sentence. Tests: a backend test reads `pg_indexes` at head and asserts each index by name **and** `indexdef` (right table, right column); a downgrade to `0009` and upgrade to head round trip, with both indexes absent after the downgrade and present after the upgrade; the drift check passes locally.

## 2. Verify

- [x] 2.1 Full backend suite (db up, `uv sync --locked --extra ollama`), ruff, pre-commit, the drift check. Record in `verification.md`.
