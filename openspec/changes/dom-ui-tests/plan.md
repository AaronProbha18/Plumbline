## Task
2.3 GIVEN the narrow-window drawer WHEN it opens and closes THEN focus moves in and returns to the menu button.

## Scope
- Guide read: `docs/guides/frontend-development-guide.md` §7.1. Focus needs real DOM events, so the file opts into jsdom.
- One new file, `frontend/src/shell/drawer-focus.dom.test.tsx`, one test.
- Renders `<SidebarDrawer>` directly with synthetic props. It makes no requests; an in-file fetch stub that throws on any request guards against a surprise one. `ResizeObserver` is stubbed only if the render needs it.
- Steps: click "Open menu"; assert `document.activeElement` is inside the dialog; press Escape; assert focus is back on the "Open menu" button.
- No CSS-hidden assertion: jsdom ignores Tailwind classes.

## Not in scope
- Guide rewrite (3.1), navigation-closes-drawer, backdrop click, focus trap on Tab.
- Any production-code change.

## Files
| File | Change |
| --- | --- |
| `frontend/src/shell/drawer-focus.dom.test.tsx` | new DOM focus test |

## Tests
- "Drawer takes focus on open and returns it to the menu button on close" (task 2.3).
- Proved to fail by temporarily breaking what it checks (e.g. asserting focus on the wrong element / removing the Escape step), then restored.

## Checks to run
- `cd frontend && npx vitest run src/shell/drawer-focus.dom.test.tsx`
- `cd frontend && npm test`
- `cd frontend && npm run lint`
- `cd frontend && npm run build`

## Risks / Questions
- Focus return and Escape handling are Base UI behaviour in jsdom (UNVERIFIED until the test runs).
- Synthetic data only.
