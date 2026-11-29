## Task
2.1 Add a `/health` fetch helper that returns the model id, or `null` on a null value or any failure, with a unit test for each case.

## Scope
- `getChatModel()` in new `frontend/src/shell/health.ts`, never throws. Guide read: frontend-development-guide (7.2 stubbed fetch).
## Not in scope
- Hook, Sidebar, App wiring (2.2).

## Files
| File | Change |
| --- | --- |
| frontend/src/shell/health.ts | helper |
| frontend/src/shell/health.test.ts | model / null / non-ok / network failure |

## Tests
- Spec scenario "No model name available" (helper half) and the present case.

## Checks to run
- `cd frontend && npm run lint && npm run build && npm test`

## Risks / Questions
- none
