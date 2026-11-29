## Task
2.2 Add a footer line under the Docs link in `Sidebar.tsx` (no footer exists today; hidden when the sidebar is collapsed) that shows the model id when the helper returns one and nothing otherwise, with tests for both scenarios (model present; no model / request failed).

## Scope
- `useChatModel` hook (fetch once on mount) beside `getChatModel`; App passes `chatModel` via AppShell and SidebarDrawer to Sidebar; Sidebar renders the line. Guide read: frontend-development-guide (colours from tokens, 7.1 static tests).
## Not in scope
- Model-name mapping, other models.

## Files
| File | Change |
| --- | --- |
| frontend/src/shell/health.ts | `useChatModel` |
| frontend/src/App.tsx | call hook, pass `chatModel` |
| frontend/src/shell/AppShell.tsx, SidebarDrawer.tsx | optional `chatModel` prop passed through |
| frontend/src/shell/Sidebar.tsx | footer line, `text-muted-foreground` token |
| frontend/src/shell/Sidebar.test.tsx | present / null / undefined / collapsed |

## Tests
- Scenarios "Footer shows the configured model" and "No model name available".

## Checks to run
- `cd frontend && npm run lint && npm run build && npm test`

## Risks / Questions
- Visual check in a browser not run by this agent (reported).
