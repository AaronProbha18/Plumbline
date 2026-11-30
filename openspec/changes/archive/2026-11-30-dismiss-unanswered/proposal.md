Issue: #60

## Why

The Unanswered list only grows: questions the documents will never answer stay at the top, and the gaps worth fixing get buried. The list is derived on every call and has no storage, so there is nowhere to hold a dismissal and no id to name a group by.

## What Changes

- New table `unanswered_questions`: one row per normalised question (case and spacing ignored), with a `uq_` `public_id` and the dismissal state (`dismissed_at`, `dismissal_reason`, `dismissal_note`). The migration backfills a row for every existing refused or thumbs-down question.
- A row is created (if missing) when an answer is recorded as a refusal and when an answer is rated thumbs down.
- `GET /unanswered` adds `id` (the `public_id`) to each group and a `dismissed` query flag (default `false`). Dismissed groups are left out by default, so the sidebar count excludes them with no client change.
- `POST /unanswered/{id}/dismiss` with optional `reason` (`fixed`, `not_a_problem`, `other`) and `note` (max 500 characters). The reason is required when the group's latest event is "Marked wrong". `POST /unanswered/{id}/restore` clears the dismissal. Unknown ids return 404 with no internal details.
- Unanswered page: a Dismiss action per row (asking for a reason on "Marked wrong" rows), a Dismissed filter, and a Restore action on dismissed rows.
- Docs: the architecture overview lists the new table and the note's classification.

## Non-Goals

- Deleting answers or feedback.
- Dismissing several questions at once.
- Per-user dismissals.
- Changing the chat's "Added to Unanswered" link on a refusal of a dismissed question: it stays and opens the page (decided at triage).

## Capabilities

### New

- none

### Modified

- `unanswered-questions`: groups gain an id; dismiss, restore and the Dismissed filter; the sidebar count excludes dismissed groups.

## Risk

| Area | Yes/No | Note |
| --- | --- | --- |
| Answer quality (retrieval, ranking, chunking, embeddings, prompts, graph) | No | Hides rows in a review list; answering is unchanged. |
| Connector / ingestion | No | |
| Auth / document ACLs | No | No user accounts yet; dismissals are global. |
| Public API or stream contract | Yes | `GET /unanswered` gains `id` and `dismissed`; two new POST routes. |
| Persistence / migration | Yes | New table, backfill, writes on refusal and thumbs-down. |
| New external dependency or service | No | |

## Impact

`backend/migrations/versions/0004_*`, `datamodel/models/plumbline/domains/rag/tables/unanswered_questions.yaml`, `backend/src/plumbline/{unanswered,feedback}.py`, `backend/src/plumbline/api/app.py`, backend tests; `frontend/src/unanswered/*`; `docs/architecture/overview.md`.
