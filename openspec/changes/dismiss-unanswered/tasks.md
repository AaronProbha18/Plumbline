## 1. Storage

- [x] 1.1 Alembic revision `0004` creates `unanswered_questions` and backfills one row per normalised refused or thumbs-down question; add `datamodel/models/plumbline/domains/rag/tables/unanswered_questions.yaml` in the same task (ADR 0004). Test upgrade, backfill and downgrade.
- [ ] 1.2 `record_answer` (when abstained) and `save_feedback` (when the rating is down) upsert the question's row in the same transaction, using the shared key expression. Test that a question repeated with different case and spacing makes one row.

## 2. API

- [ ] 2.1 `list_groups` and `GET /unanswered` return `id` per group and accept `dismissed` (default false). Tests for both filter values and that the default count excludes dismissed groups.
- [ ] 2.2 `POST /unanswered/{id}/dismiss` stores the dismissal, requires a reason when the latest event is Marked wrong (422 without), and returns 404 for an unknown id. Tests that answers and feedback are unchanged and that a later refusal stays hidden with a higher count.
- [ ] 2.3 `POST /unanswered/{id}/restore` clears the dismissal and returns 404 for an unknown id. Test that the group returns with its full count.

## 3. Frontend

- [ ] 3.1 `unanswered/api.ts` and `useUnanswered` carry `id`, the `dismissed` filter, and `dismiss` / `restore` calls, with tests.
- [ ] 3.2 Dismiss action per row; "Marked wrong" rows ask for a reason (Fixed, Not a real problem, Other) with an optional note before dismissing. Tests for both row kinds, accessible names and focus.
- [ ] 3.3 Dismissed filter listing dismissed rows with a Restore action; the sidebar count refreshes after dismiss and restore. Tests, including 4.5:1 text contrast for the new controls.

## 4. Docs

- [ ] 4.1 `docs/architecture/overview.md`: replace "the Unanswered list has no table of its own" with the new table, and record the key and the dismissal note under OQ-ANSWERS-001.
