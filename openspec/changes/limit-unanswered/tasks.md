## 1. API

- [x] 1.1 `list_groups` caps `items` at `LIMIT = 100` (newest first) while `counts` stays the full total; replace the `ponytail:` comment with the remaining ceiling. Tests: 101 groups return 100 items, the newest, with `counts.open == 101`; fewer than 100 are unchanged.

## 2. Frontend

- [x] 2.1 `App.tsx` passes `unanswered.counts.open` as the sidebar count. Test that the count is the true number when `items` is shorter than `counts.open`.
- [x] 2.2 The Unanswered page shows "Showing the 100 most recent of N" when the current tab's count exceeds the items listed, and nothing otherwise. Tests for both cases.

## 3. Docs

- [x] 3.1 `docs/architecture/overview.md`: the `GET /unanswered` steps state the 100-item limit and that the sidebar count comes from `counts.open`.
- [x] 3.2 `docs/guides/backend-development-guide.md`: the §2.1 `GET /unanswered` row states the 100-item limit.
