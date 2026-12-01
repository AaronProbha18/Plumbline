Issue: #81

## Why

The Documents page's type filter (All / PDF / Word) counts every document while the list shows only the selected collection, so the counts and the list disagree.

## What Changes

- In `frontend/src/documents/DocumentsPage.tsx`, compute each type button's count from `filterBySelection(documents, selected)` instead of `documents`. The search query still does not affect the counts.
- A DOM test selects a collection, then Unsorted, then All documents, and checks the counts each time, including that typing a search query leaves them unchanged.

## Confirmed Low-Risk

One expression in one frontend component plus a test; no API, data, retrieval or answer change. Answer quality: No (recorded at triage; the bug form has no such field).

## Impact

`frontend/src/documents/DocumentsPage.tsx`, `frontend/src/documents/documents.dom.test.tsx`.
