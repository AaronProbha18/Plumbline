## Task
2.2 `POST /unanswered/{id}/dismiss` stores the dismissal, requires a reason when the latest event is Marked wrong (422 without), and returns 404 for an unknown id. Tests that answers and feedback are unchanged and that a later refusal stays hidden with a higher count.

## Scope
- `unanswered.dismiss` + `DismissRequest` + `ReasonRequired` (domain exception mapped to 422 at the route, guide s3.1); route returns 204 / 404 "Not found". Latest event computed all-time with `_KEY`. Guides read: backend guide s2, s3, s8; guide status table updated.

## Not in scope
- restore (2.3), frontend.

## Files
| File | Change |
| --- | --- |
| backend/src/plumbline/unanswered.py | dismiss, request model, exception |
| backend/src/plumbline/api/app.py | dismiss route |
| backend/tests/test_unanswered.py, test_unanswered_api.py | tests |
| docs/guides/backend-development-guide.md | status rows |

## Tests
- Spec scenarios: dismiss leaves list with data unchanged; asked again stays hidden, count grows; Marked wrong needs reason and it is stored; unknown id 404.

## Checks to run
- ruff check/format; full pytest

## Risks / Questions
- none
