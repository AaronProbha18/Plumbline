## Task
2.1 Documents uses `PageHeader` with "N documents. Plumbline answers only from these." and `PageBody`; content keeps `max-w-[44rem]`, left-aligned. Existing upload, search, filter and delete tests still pass; add a test that the page renders through `PageHeader` with exactly one `h1`.

## Scope
- DocumentsPage wraps content in PageHeader + PageBody + inner `max-w-[44rem]` div (no mx-auto). Guide read: frontend-development-guide.
## Not in scope
- Connectors, docs guide.

## Files
| File | Change |
| --- | --- |
| frontend/src/documents/DocumentsPage.tsx | use PageHeader/PageBody |
| frontend/src/documents/DocumentsPage.test.tsx | add PageHeader test |
| frontend/src/shell/AppShell.test.tsx | update the old h1 class assertion |

## Tests
- One h1, border-b, description text with N (singular for 1).

## Checks to run
- cd frontend: npm run lint && npm run build; npm test from D:\ path

## Risks / Questions
- none
