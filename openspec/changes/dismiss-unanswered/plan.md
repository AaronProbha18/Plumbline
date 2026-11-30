## Task
2.3 `POST /unanswered/{id}/restore` clears the dismissal and returns 404 for an unknown id. Test that the group returns with its full count.

## Scope
- `unanswered.restore` clears dismissed_at, reason, note; route 204 / 404 "Not found". Guides read: backend guide s2, s8; status table updated.

## Not in scope
- frontend (3.x).

## Files
| File | Change |
| --- | --- |
| backend/src/plumbline/unanswered.py | restore |
| backend/src/plumbline/api/app.py | restore route |
| backend/tests/test_unanswered.py, test_unanswered_api.py | tests |
| docs/guides/backend-development-guide.md | status row |

## Tests
- Restore returns group with full count (including asks while dismissed); unknown id 404.

## Checks to run
- ruff check/format; full pytest

## Risks / Questions
- none
