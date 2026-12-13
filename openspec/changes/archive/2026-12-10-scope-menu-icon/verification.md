## Checks (run in this session, in `frontend/` unless noted)
| Command | Result |
| --- | --- |
| `npm run lint` | pass, no output |
| `npm run build` (includes typecheck) | pass, only the chunk-size warning |
| `npm test` | pass, 652 of 652 tests (after merging `main`, which added #210, #208 and #213) |
| `openspec validate scope-menu-icon` (repo root) | valid |
| `openspec validate --all` | 27 passed, 0 failed |
| `python scripts/check_links.py` | links ok (489 files) |
| `uvx pre-commit` on each commit | pass |

The implementation run saw 2 tests fail in 1 of 3 full runs. The names were not captured and later runs, including this one, passed. Cause unknown, suspected load.

## Scenario coverage
| Scenario | Test |
| --- | --- |
| Narrow chat header | `ChatHeader.test.tsx` (one row, order title, scope, switch, no wrap, long title) and `scope-menu.dom.test.tsx` (icon-only classes, name "Search scope: HR Policies", menu opens) |
| Pages with a page action | `PageHeader.test.tsx` (keeps `flex-wrap` and the full-width action row) |
| Task 1.3 tooltip (not a scenario) | `scope-menu.dom.test.tsx` (focus shows "Search scope: HR Policies"); #213's guard tests still pass |
| The other "Theme switch" scenarios | Unchanged by this change; covered by #209's tests, which pass |

jsdom evaluates no media queries, so these tests assert the `sm:` classes and DOM order. They do not prove rendering at 360 px.

## Deviations
- Task 1.3 was first skipped because #213 was not on `main`. #213 (PR #226) has since merged, so it is done: the scope trigger is wrapped in `WithTooltip` with the same words as its `aria-label` ("Search scope: All documents", or the collection names), tested in `scope-menu.dom.test.tsx`. The cut-off chat title tooltip is #213's `CutOffTooltip` in `ChatHeader`, which came in with the merge.
- The trigger's tooltip also shows at `sm` and wider, where the label is visible and may be truncated (`max-w-64`). Showing it only when collapsed would need a JS breakpoint.
- `docs/use/asking-questions.md` gained one sentence saying the menu shows only its icon on a narrow screen. No other doc describes the narrow layout.

## Browser check
Owner's check at 360 px and 320 px (a long title truncates, the icon and toggle stay on row 1, the menu opens from the icon): PASS.

## Verdict
PASS.
