## Context

`unanswered.list_groups` derives groups from `answers LEFT JOIN feedback` on each call, keyed by `lower(regexp_replace(btrim(question), '\s+', ' ', 'g'))`. Groups have no id. The two-identifier rule keeps integer ids inside the backend. Answers are written by `feedback.record_answer`, thumbs-down by `feedback.save_feedback`.

## Decisions

### A per-question row with a public id (triage decision, option a)

- **Choice**: Table `unanswered_questions` with a unique `key`, the same normalised text the list groups by, and a `uq_` `public_id`.
- **Alternatives**: Send the normalised question in the request body (option b). Rejected: free text that may hold personal details (OQ-ANSWERS-001) would travel in every request.
- **Why**: Each group gets a stable opaque id, and the dismissal lives on the question, not on an answer, so new asks of the same question stay hidden.
- **ADR**: none (follows the existing two-identifier convention)

### Create rows on write, backfill once

- **Choice**: `INSERT ... ON CONFLICT (key) DO NOTHING` in `record_answer` when the answer abstained, and in `save_feedback` when the rating is down, in the same transaction. Migration `0004` backfills from existing refused and thumbs-down answers.
- **Alternatives**: Create rows inside `GET /unanswered` (rejected: a GET should not write). Create rows lazily on dismiss (rejected: the list then has no id to dismiss by).
- **Why**: Every listed group has a row before anyone sees it.

### Normalisation in one place

- **Choice**: The key expression lives once (the existing `_KEY` SQL in `unanswered.py`), reused by the upsert and the list. The migration copies it, as migrations must not import app code.
- **Why**: If the list and the table normalised differently, a group could miss its row.

### Reason rule enforced in the API

- **Choice**: `dismiss` returns 422 when the group's latest event is "Marked wrong" and `reason` is missing. The table only `CHECK`s the allowed values and the note length.
- **Alternatives**: A DB `CHECK` (rejected: the rule depends on the latest event, which is not on this row).

### Count keeps growing while hidden

- **Choice**: Counts stay derived from `answers` and `feedback`; the dismissal only filters. Restore shows the full count with no extra work.

### Chat link unchanged (triage decision)

- **Choice**: A refusal of a dismissed question still shows "Added to Unanswered" and links to the page. Avoids a dismissal lookup on the chat path.

## Interfaces

```python
# GET /unanswered?days=30&dismissed=false
{"items": [{"id": "uq_...", "question": str, "count": int, "last_asked_at": str,
            "reason": "not_in_documents" | "marked_wrong", "feedback_reason": str | None,
            "dismissal_reason": str | None}]}  # dismissal_reason set only when dismissed=true

# POST /unanswered/{id}/dismiss  -> 204; 404 {"detail": "Not found"}; 422 when a Marked wrong group has no reason
class DismissRequest(BaseModel):
    reason: Literal["fixed", "not_a_problem", "other"] | None = None
    note: str | None = Field(default=None, max_length=500)

# POST /unanswered/{id}/restore  -> 204; 404 {"detail": "Not found"}
```

## Data

```sql
CREATE TABLE unanswered_questions (
  id               bigserial PRIMARY KEY,
  public_id        text UNIQUE NOT NULL,
  key              text UNIQUE NOT NULL,
  dismissed_at     timestamptz,
  dismissal_reason text CHECK (dismissal_reason IN ('fixed', 'not_a_problem', 'other')),
  dismissal_note   text CHECK (char_length(dismissal_note) <= 500),
  created_at       timestamptz NOT NULL DEFAULT now(),
  updated_at       timestamptz NOT NULL DEFAULT now()
);
```

Mirrored in `datamodel/models/plumbline/domains/rag/tables/unanswered_questions.yaml` (ADR 0004).

## Risks / Open Questions

- OPEN QUESTION (joins OQ-ANSWERS-001): `key` holds the normalised question and `dismissal_note` is free text. Both share the existing classification and retention question; no separate rule here.
- UNVERIFIED - confirm by reading `new_public_id` in `ingestion.py`: whether the migration backfill can generate `uq_` ids in SQL with the same format.
