## Task
1.2 `record_answer` (when abstained) and `save_feedback` (when the rating is down) upsert the question's row in the same transaction, using the shared key expression. Test that a question repeated with different case and spacing makes one row.

## Scope
- `unanswered.ensure_row(conn, answer_public_id)` reuses `_KEY`; called from both writers inside `conn.transaction()`. Guide read: backend guide s1, s8.

## Not in scope
- list/API changes (2.x); no change to the up-rating path (a row stays once created).

## Files
| File | Change |
| --- | --- |
| backend/src/plumbline/unanswered.py | add `ensure_row` |
| backend/src/plumbline/feedback.py | call it in both writers, wrapped in a transaction |
| backend/tests/test_unanswered.py | row tests |

## Tests
- Case/spacing variants of refused + thumbs-down make one `uq_` row.
- Answered and thumbs-up make none; unknown answer makes none.

## Checks to run
- `uv run ruff check . && uv run ruff format --check .`; `uv run python -m pytest` (backend)

## Risks / Questions
- none
