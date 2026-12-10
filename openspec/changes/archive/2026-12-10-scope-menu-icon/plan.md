## Task
1.1, 1.2 and 1.3 of `tasks.md` (planned together; the change is `rag-rapid` and small).

## Scope
- 1.1: `ScopeMenu` trigger shows only its icon below `sm` (640 px) with Tailwind `sm:` classes. The `aria-label` "Search scope: …" is unchanged, so the name survives `display: none` on the text. The menu opens as before.
- 1.2: `ChatHeader` is one row at every width: title (truncated), scope, theme switch. `PageHeader` is untouched, so a page with an action keeps its second row.
- 1.3: conditional on #213 being on `main`. It is not, so no code change; `verification.md` records the skip, and #213 adds the tooltips.
- Guides read: `docs/guides/frontend-development-guide.md`.

## Not in scope
- Tooltips and the cut-off-text tooltip (#213).
- `PageHeader` layout.
- A real-browser check at 360 px and 320 px (the owner's).

## Files
| File | Change |
| --- | --- |
| `frontend/src/chat/ScopeMenu.tsx` | icon-only trigger below `sm`, same `aria-label` |
| `frontend/src/chat/ChatHeader.tsx` | remove `flex-wrap`, `order-3 w-full`, so one row |
| `frontend/src/chat/scope-menu.dom.test.tsx` | name kept, classes, menu opens |
| `frontend/src/chat/ChatHeader.test.tsx` | one row, order title, scope, switch |
| `frontend/src/shell/PageHeader.test.tsx` | page action keeps its second row |
| `docs/use/asking-questions.md` | one sentence on the icon-only menu |

## Tests
- Narrow chat header (spec scenario): class and DOM-order assertions. jsdom evaluates no media queries, so these do not prove rendering at 360 px.
- Pages with a page action: `PageHeader.test.tsx`.

## Checks to run
- `npm run lint`, `npm run build`, `npm test` in `frontend/`; `uvx pre-commit run --files <changed>`.

## Risks / Questions
- Overflow below 360 px is unchecked. The owner checks 360 px and 320 px in a browser.
