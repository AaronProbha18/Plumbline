## Task
2.2 Connectors uses `PageHeader` (its existing description) and `PageBody`; content keeps `max-w-6xl`, left-aligned. Existing tests still pass; add a test that the page renders through `PageHeader` with exactly one `h1`.

## Scope
- ConnectorsView wraps content in PageHeader + PageBody + inner `max-w-6xl space-y-6` div (no mx-auto).
## Not in scope
- Docs guide, verification.

## Files
| File | Change |
| --- | --- |
| frontend/src/connectors/ConnectorsPage.tsx | use PageHeader/PageBody |
| frontend/src/connectors/ConnectorsPage.test.tsx | add PageHeader test |

## Tests
- One h1 and border-b via the static view.

## Checks to run
- cd frontend: npm run lint && npm run build; npm test from D:\ path

## Risks / Questions
- none
