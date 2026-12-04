## Context

`unanswered.list_groups` runs one query for all groups in the range, splits them by dismissal in Python, and returns `{"items", "counts"}` (#67). Groups are ordered newest `last_asked_at` first. `App.tsx` passes `unanswered.items.length` as the sidebar count.

## Decisions

### A fixed cap, not paging (triage decision)

- **Choice**: `items` holds at most `LIMIT = 100` groups, the newest by last asked; the page shows "Showing the 100 most recent of N" with N from `counts` for the current tab.
- **Alternatives**: Cursor or offset paging (rejected: no per-user views to page, and the oldest gaps matter least). A `limit` query parameter (rejected: no caller needs another value).
- **Why**: Smallest change that bounds the response and tells the person there is more.
- **ADR**: none (local to this change)

### Cap in Python after the split

- **Choice**: Slice the already-filtered list: `shown[:LIMIT]`. `counts` keeps using every row.
- **Alternatives**: `LIMIT` in SQL (rejected for now: `counts` needs every group, so the query reads them all anyway; a second count query would be needed).
- **Why**: One line; the response and rendering are bounded, which is what the issue asks.
- A `ponytail:` comment records the remaining ceiling: the query still reads every group in the range; move to SQL `LIMIT` plus a separate count query if that becomes slow.

### Sidebar uses `counts.open` (triage decision)

- **Choice**: `App.tsx` passes `unanswered.counts.open`.
- **Why**: `items.length` would stop at 100.

## Interfaces

```python
LIMIT = 100  # in unanswered.py

# GET /unanswered  (shape unchanged; items capped)
{"items": [...at most 100, newest first...], "counts": {"open": int, "dismissed": int}}
```

## Data

none

## Risks / Open Questions

- None open. Both issue questions were decided at triage.
