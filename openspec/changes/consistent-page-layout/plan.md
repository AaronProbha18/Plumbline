## Task
1.1 Add `shell/PageHeader.tsx` (`PageHeader` with title, optional description and action; `PageBody` with the content padding), copied from the Unanswered page's classes, and move Unanswered onto it with no visual change. Test: one `h1`, the header bar has the bottom border and `px-4 md:px-10` padding, and the description and action render only when given.

## Scope
- New PageHeader and PageBody; Unanswered uses them. Guide read: frontend-development-guide (§6 tokens only, §7 static-markup tests).
## Not in scope
- Documents, Connectors, docs guide.

## Files
| File | Change |
| --- | --- |
| frontend/src/shell/PageHeader.tsx | new |
| frontend/src/shell/PageHeader.test.tsx | new |
| frontend/src/unanswered/UnansweredPage.tsx | use PageHeader/PageBody |

## Tests
- Static markup: one h1, border-b and px-4 md:px-10, description/action only when given, PageBody padding.

## Checks to run
- cd frontend: npm run lint && npm run build; npm test from D:\ path

## Risks / Questions
- none
