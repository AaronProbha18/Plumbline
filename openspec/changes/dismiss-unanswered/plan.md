## Task
3.3 Dismissed filter listing dismissed rows with a Restore action; the sidebar count refreshes after dismiss and restore. Tests, including 4.5:1 text contrast for the new controls.

## Scope
- "Show" select (Open questions / Dismissed) on the page; dismissed rows show "Dismissed: <reason>" and a Restore button (no Dismiss, no Add a document).
- `UnansweredPage` takes `onChanged`, called after dismiss and restore; `AppShell` passes the existing `onAnswer` refresh so the sidebar count updates. Guide read: frontend guide s4-s7; sidebar and Unanswered a11y bullets updated.

## Not in scope
- Any backend change; no new colour tokens.

## Files
| File | Change |
| --- | --- |
| frontend/src/unanswered/UnansweredPage.tsx | filter, Restore, onChanged |
| frontend/src/shell/AppShell.tsx | pass onAnswer as onChanged |
| frontend/src/unanswered/UnansweredPage.test.tsx, unanswered.dom.test.tsx | tests |
| frontend/src/design-tokens.test.ts | contrast test for the page's text colours and button pairs |
| docs/guides/frontend-development-guide.md | a11y bullets |

## Tests
- Spec "Restore returns the full count" (list reappears with Restore), "Sidebar count excludes dismissed", keyboard names; contrast pairs measured in both themes.

## Checks to run
- `npm run lint && npm run build`; `npm test`

## Risks / Questions
- none
