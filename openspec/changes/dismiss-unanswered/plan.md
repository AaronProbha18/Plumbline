## Task
2.1 `list_groups` and `GET /unanswered` return `id` per group and accept `dismissed` (default false). Tests for both filter values and that the default count excludes dismissed groups.

## Scope
- Join `unanswered_questions` in the list query; return `id` (public_id) and `dismissal_reason`; `dismissed` filter on `list_groups` and the route. Guides read: backend guide s2, s8; guide row for GET /unanswered updated.

## Not in scope
- dismiss/restore endpoints (2.2, 2.3).

## Files
| File | Change |
| --- | --- |
| backend/src/plumbline/unanswered.py | join, id, dismissal_reason, filter |
| backend/src/plumbline/api/app.py | `dismissed` query param |
| backend/tests/test_unanswered.py, test_unanswered_api.py | key sets, filter tests |
| docs/guides/backend-development-guide.md | GET /unanswered row |

## Tests
- Both filter values; default excludes dismissed; ids are `uq_`; no internal id leaks.

## Checks to run
- ruff check/format; pytest unanswered + boundaries

## Risks / Questions
- none
