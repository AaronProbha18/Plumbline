## Context

`unanswered._QUERY` builds in-range events (`ev`), the latest event per key and per-key aggregates, joins `unanswered_questions` on the key, and filters on `dismissed_at IS NOT NULL = %(dismissed)s`. `dismissed_at` exists since #60. The sidebar counts `items` from `days=30`, `dismissed=false`.

## Decisions

### Counts in the same response (triage decision)

- **Choice**: `GET /unanswered` returns `{"items": [...], "counts": {"open": int, "dismissed": int}}`. The counts are computed over both states before the `dismissed` filter is applied.
- **Alternatives**: The page makes a second `GET /unanswered?dismissed=<other>` call (rejected: two requests and two loading states for one number).
- **Why**: One round trip; the counts and the list can't disagree.
- **ADR**: none (local to this change)

### Counts follow the date range (triage decision)

- **Choice**: `counts` use the same `days` as `items`.
- **Why**: The tab count then equals the length of the list shown when that tab is selected.

### Asks since dismissal within the range

- **Choice**: `count_since_dismissed` = in-range events of the group with `created_at > dismissed_at`; `0` for open groups.
- **Why**: Consistent with "Asked N times", which is also in-range; it can never exceed `count`.

### One query, filtered in SQL

- **Choice**: Compute the per-group rows for both states in one CTE, take the counts with `count(*) FILTER (WHERE ...)` and the items with the existing `dismissed` filter.
- **Alternatives**: Count in Python over both states (rejected: transfers every group of the other state for one number).

## Interfaces

```python
# GET /unanswered?days=30&dismissed=true
{
  "items": [{"id": "uq_...", "question": str, "count": int, "last_asked_at": str,
             "reason": "not_in_documents" | "marked_wrong", "feedback_reason": str | None,
             "dismissal_reason": str | None,
             "dismissed_at": str | None,          # ISO 8601, null when open
             "count_since_dismissed": int}],      # 0 when open or never asked again
  "counts": {"open": int, "dismissed": int},
}
```

```ts
type UnansweredResponse = { items: UnansweredGroup[]; counts: { open: number; dismissed: number } }
```

## Data

none (`unanswered_questions.dismissed_at` exists).

## Risks / Open Questions

- None open. Both issue questions were decided at triage.
