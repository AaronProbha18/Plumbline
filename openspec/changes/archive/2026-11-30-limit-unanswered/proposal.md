Issue: #69

## Why

`GET /unanswered` returns every group for the range and the page renders them all; on All time in a busy deployment the list is unbounded. A `ponytail:` comment in `unanswered.py` names this ceiling.

## What Changes

- `GET /unanswered` returns at most the 100 newest groups (by last asked) in `items`. `counts` stays the full number of open and dismissed groups for the range.
- The Unanswered page shows "Showing the 100 most recent of N" when the current tab's count exceeds the items shown, and nothing extra otherwise.
- The sidebar's Unanswered count reads `counts.open` instead of `items.length`, so it stays the true number past the limit.
- The `ponytail:` comment about the unbounded list is replaced by one naming what is left: the query still reads every group to compute `counts`.
- Docs: the architecture overview's `GET /unanswered` steps state the limit.

## Non-Goals

- Paging, search or sorting changes.
- A configurable limit.

## Capabilities

### New

- none

### Modified

- `unanswered-questions`: the list endpoint is capped at 100 items; the page says when more exist; the sidebar count comes from `counts`.

## Risk

| Area | Yes/No | Note |
| --- | --- | --- |
| Answer quality (retrieval, ranking, chunking, embeddings, prompts, graph) | No | Bounds a review list. |
| Connector / ingestion | No | |
| Auth / document ACLs | No | |
| Public API or stream contract | Yes | `items` is capped at 100; `counts` is unchanged and now the only source of totals. |
| Persistence / migration | No | |
| New external dependency or service | No | |

## Impact

`backend/src/plumbline/unanswered.py`, backend tests; `frontend/src/App.tsx`, `frontend/src/unanswered/UnansweredPage.tsx`, frontend tests; `docs/architecture/overview.md`.
