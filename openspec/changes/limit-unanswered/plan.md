## Task
1.1 `list_groups` caps `items` at `LIMIT = 100` (newest first) while `counts` stays the full total; replace the `ponytail:` comment with the remaining ceiling. Tests: 101 groups return 100 items, the newest, with `counts.open == 101`; fewer than 100 are unchanged.

## Scope
- Add module constant `LIMIT = 100` in `unanswered.py`; return `shown[:LIMIT]` (rows already ordered newest `last_at` first).
- `counts` still computed from all `rows`.
- Replace the `# ponytail: unbounded` comment with the remaining ceiling: the query still reads every group in the range; move to SQL `LIMIT` plus a separate count query if slow.
- Guide read: `docs/guides/backend-development-guide.md` (thin routes, `ponytail:` comments mark ceilings, db tests use the `db` marker).

## Not in scope
- Route changes (`api/app.py` passes the result through; shape unchanged).
- Frontend (2.x) and docs (3.x, incl. the guide's `GET /unanswered` row).
- SQL `LIMIT`, a `limit` query param, paging.

## Files
| File | Change |
| --- | --- |
| backend/src/plumbline/unanswered.py | add `LIMIT = 100`; slice `shown`; update `ponytail:` comment and docstring |
| backend/tests/test_unanswered.py | add cap tests |

## Tests
- `test_items_are_capped_at_the_limit_newest_first`: insert `LIMIT + 1` distinct refused questions with distinct ages (via `_add(age_days=...)`, oldest = one more day), assert `len(items) == LIMIT`, the oldest is absent, `counts["open"] == LIMIT + 1`. Covers "More groups than the limit".
- `test_fewer_than_the_limit_are_unchanged`: 3 questions return 3 items, counts match. Covers "Fewer groups than the limit".
- Cap applies per tab: with dismissed listing, items are capped while `counts` stay full (kept small by asserting on the open case only; skipped unless cheap).

## Checks to run
- `cd backend && uv run ruff check . && uv run ruff format --check .`
- `cd backend && uv run pytest tests/test_unanswered.py -q -rs` (needs Postgres; confirm tests ran, not skipped)
- `cd backend && uv run pytest -q`

## Risks / Questions
- 101 rows via `_add` is ~101 inserts; fine. Uses `age_days` integers, so ordering is deterministic.
- None otherwise.
