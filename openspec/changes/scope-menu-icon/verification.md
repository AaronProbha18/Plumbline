## Checks (run in this session, in `frontend/` unless noted)
| Command | Result |
| --- | --- |
| `npm run lint` | pass, no output |
| `npm run build` (includes typecheck) | pass, only the chunk-size warning |
| `npm test` | pass, 569 of 569 tests |
| `openspec validate scope-menu-icon` (repo root) | valid |
| `uvx pre-commit` on each commit | pass |

The implementation run saw 2 tests fail in 1 of 3 full runs. The names were not captured and later runs, including this one, passed. Cause unknown, suspected load.

## Scenario coverage
| Scenario | Test |
| --- | --- |
| Narrow chat header | `ChatHeader.test.tsx` (one row, order title, scope, switch, no wrap, long title) and `scope-menu.dom.test.tsx` (icon-only classes, name "Search scope: HR Policies", menu opens) |
| Pages with a page action | `PageHeader.test.tsx` (keeps `flex-wrap` and the full-width action row) |
| The other "Theme switch" scenarios | Unchanged by this change; covered by #209's tests, which pass |

jsdom evaluates no media queries, so these tests assert the `sm:` classes and DOM order. They do not prove rendering at 360 px.

## Deviations
- Task 1.3 is skipped and unticked: #213 is not on `main` (it is open as PR #226). #213 adds the collapsed trigger's tooltip ("Search scope: …") and the cut-off-title tooltip. Its plan carries the matching note.
- `docs/use/asking-questions.md` gained one sentence saying the menu shows only its icon on a narrow screen. No other doc describes the narrow layout.

## Pending
- Owner's browser check at 360 px and 320 px: a long title truncates, the icon and toggle stay on row 1, the menu opens from the icon.

## Verdict
PASS for the automated checks. The browser check is open.
