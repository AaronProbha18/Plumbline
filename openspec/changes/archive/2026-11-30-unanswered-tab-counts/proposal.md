Issue: #67

## Why

The Unanswered page design shows group counts on the Open and Dismissed tabs and, on dismissed rows, the dismissal date and asks since dismissal. `GET /unanswered` returns one list per `dismissed` value with no dismissal date, so the page shipped in #60 without them.

## What Changes

- `GET /unanswered` returns `{items, counts}`: `counts` is `{open, dismissed}`, the number of groups in each state for the requested `days` range, whichever `dismissed` value was asked for.
- Each group adds `dismissed_at` (null when open) and `count_since_dismissed`: in-range asks after `dismissed_at`, `0` when open or not asked again.
- The Open and Dismissed tabs show their counts; a dismissed row shows "dismissed <date>", plus "<n> since dismissed" when n > 0.
- Docs: the `GET /unanswered` walkthrough in the architecture overview lists the new fields.

## Non-Goals

- Changing the sidebar count (it still counts `items` of `days=30`, `dismissed=false`).
- Storing the counts: they stay derived from `answers` and `feedback`.

## Capabilities

### New

- none

### Modified

- `unanswered-questions`: the list endpoint returns tab counts and per-group dismissal detail; the page shows them.

## Risk

| Area | Yes/No | Note |
| --- | --- | --- |
| Answer quality (retrieval, ranking, chunking, embeddings, prompts, graph) | No | Read-only counts on a review list. |
| Connector / ingestion | No | |
| Auth / document ACLs | No | |
| Public API or stream contract | Yes | Additive: `counts` at the top level, `dismissed_at` and `count_since_dismissed` per group. |
| Persistence / migration | No | `dismissed_at` already exists on `unanswered_questions` (#60). |
| New external dependency or service | No | |

## Impact

`backend/src/plumbline/unanswered.py`, `backend/src/plumbline/api/app.py`, backend tests; `frontend/src/unanswered/*`; `docs/architecture/overview.md`.
