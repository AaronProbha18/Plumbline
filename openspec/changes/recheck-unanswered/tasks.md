## 1. Storage

- [x] 1.1 Alembic revision `0005` adds `resolved_at`, `resolved_document_id` (FK `documents`, `ON DELETE SET NULL`), `resolved_document_title` and `last_rechecked_at` to `unanswered_questions`; update `datamodel/models/plumbline/domains/rag/tables/unanswered_questions.yaml` in the same task (ADR 0004). Test upgrade and downgrade.

## 2. API

- [x] 2.1 `list_groups` adds `may_be_answered` and hides resolved groups unless they have an event newer than `resolved_at`. Tests: an upload marks rows and removes none; a re-check after the upload clears the mark; a resolved group stays hidden after its document is deleted and returns after a new failed ask.
- [ ] 2.2 `unanswered.recheck` and `POST /unanswered/{id}/recheck`: invoke `build_graph` without the recorder; resolve with the first citation on a cited answer, stamp `last_rechecked_at` on a refusal; 404 unknown or dismissed, 503 on pipeline failure with nothing written. Tests with a stub graph: answers, conversations and counts unchanged in every case.

## 3. Frontend

- [ ] 3.1 `unanswered/api.ts` and `useUnanswered`: `may_be_answered` and a `recheck` call, with tests.
- [ ] 3.2 "May be answered now" mark and a per-row Re-check action with its result (row leaves, mark clears, or a row error). Tests for all three, accessible names and focus.
- [ ] 3.3 Re-check all: one request at a time over open rows, progress in a live region, continue past a failed row, stop on unmount. Tests for order, progress announcement, continue-on-error and abort.

## 4. Docs

- [ ] 4.1 `docs/architecture/overview.md`: the new columns and the recheck route; a guide note that a re-check holds the local model, so chat waits behind it.
