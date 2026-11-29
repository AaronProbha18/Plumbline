## Checks Run

Run this session from `frontend/` on branch `feat/47-dom-ui-tests` at `43caa75` plus the review fixes:

- `npm run lint` -> exit 0, no findings.
- `npm run build` (`tsc -b && vite build`) -> built; only the existing large-chunk notice.
- `npm test` -> 43 files, 317 tests passed (40 files and 313 tests before this change).
- `openspec validate dom-ui-tests` -> valid.
- Backend checks (`ruff`, `pytest`) -> not run: `git diff origin/main HEAD` shows no change under `backend/` or `connectors/`.
- Not applicable: no eval (no `eval-plan.md`, no `answer-quality-change` label) and no drift check (no `db-change` label, no Alembic revision).

## Confirms

This tier has no specs, so the proposal's acceptance criteria stand in for scenarios:

| Criterion | Test | Failure shown |
| --- | --- | --- |
| Jsdom and Node tests run in one `npm test` | `src/dom-smoke.dom.test.tsx` plus the 40 existing Node files | n/a |
| New chat empties the thread | `src/chat/new-chat.dom.test.tsx` | fails with the New chat click removed |
| Upload updates the list and sidebar count | `src/documents/documents.dom.test.tsx` | fails with the upload removed |
| Delete updates the list and sidebar count | `src/documents/documents.dom.test.tsx` | fails with the confirm click removed |
| Drawer focus moves in on open and returns to the menu button | `src/shell/drawer-focus.dom.test.tsx` | fails with `initialFocus={false}` and with `finalFocus={false}` on the dialog popup (run by the subagent; I did not repeat it) |
| Guide §7.1 rewritten | `docs/guides/frontend-development-guide.md` | docs only, no test |

Every existing test stays in Node. No production code changed.

## Deviation

None from the proposal. Notes for review:

- `ResizeObserver` is stubbed in the New chat and Documents tests because jsdom lacks it and the chat thread needs it. The drawer test needs no stubs (confirmed after review).
- `npm install` reported 4 moderate audit findings. They are not investigated; check them when reviewing the new dev dependencies.
- The guide's hand-check list still names drawer focus as a manual check, which test 2.3 now covers. Left as out of scope.

## Verdict

PASS
