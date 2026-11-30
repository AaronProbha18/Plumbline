## 1. API

- [ ] 1.1 `list_groups` and `GET /unanswered` return `counts: {open, dismissed}` for the `days` range, and per group `dismissed_at` and `count_since_dismissed`. Tests: counts match under both `dismissed` values and follow `days`; an ask after dismissal is counted, one before is not; open groups have null/0; no internal ids, scores or answer text in the response.

## 2. Frontend

- [ ] 2.1 `unanswered/api.ts` and `useUnanswered` carry `counts`, `dismissed_at` and `count_since_dismissed`, with tests; the sidebar count is unchanged.
- [ ] 2.2 The Open and Dismissed tabs show their counts for the selected range. Tests, including accessible names that include the count.
- [ ] 2.3 Dismissed rows show "dismissed <date>" and "<n> since dismissed" only when n > 0. Tests for both cases.

## 3. Docs

- [ ] 3.1 `docs/architecture/overview.md`: the `GET /unanswered` steps list `counts`, `dismissed_at` and `count_since_dismissed`.
