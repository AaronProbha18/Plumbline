## Checks Run

Run this session on `feat/213-tooltips` at e2b8c8f (from `frontend/` unless noted):

- `npm run lint` -> exit 0, no findings
- `npm run build` (`tsc -b && vite build`) -> built, no type errors
- `npm test` -> 69 files, 604 tests passed
- `python scripts/check_links.py` (repo root) -> links ok (474 files)
- `openspec validate tooltips` -> Change 'tooltips' is valid
- `uvx pre-commit` -> passed on every commit (run by each commit)

No `db-change`, no `answer-quality-change`: no drift check, no eval.

## Confirms

Scenario -> test (`tooltip.dom.test.tsx` = ui, `tooltips.dom.test.tsx` = call sites, `tooltip-guards.dom.test.tsx` = guards):

| Scenario | Test |
| --- | --- |
| Icon-only button | `tooltips`: "icon-only buttons say their name" (chat rows, document rows, drawer, toast, theme switch, Stop generating), plus the guard over 11 views |
| Sidebar collapse in both states | `tooltips`: collapse button expanded and collapsed |
| Cut-off text | `tooltips`: chat title, chat header title, starter question and source, each cut off and fitting |
| Disabled controls say why | `tooltips`: Re-check all (no open questions, already running, enabled), Send (empty, then with a question), hover and focus |
| Model status | `tooltips`: "model status" (reason on hover and focus, none without) |
| Timing and hand-off | `ui`: 500 ms first hover, instant neighbour |
| Open and close | `ui`: focus, Esc, blur, pointer leave |
| Touch | `ui`: tap opens nothing |
| Guards | `guards`: 11 views, plus a self-test that fails on a bare button and a native title |

Tests use jsdom, so layout is stubbed (`scrollWidth`/`clientWidth`). Browser check (hover delay, focus, touch shows nothing, cut-off measurement, hover reaching a disabled control through its wrapper, the popup arrow): confirmed by the owner, not run by this session.

## Deviation

- 2.5 skipped, as the PRs are not on `main`: citation chip (#208), toast × "Dismiss" (#212), scope switcher (#222). Whichever lands second adds its tooltip, or the guard test fails.
- 2.2: document titles get no tooltip. They wrap and are never cut off.
- Beyond the Impact list: the existing `EmbeddingMismatchToast` × gets a "Dismiss" tooltip (the guard requires one; #212 replaces that toast).
- Added `--tooltip` and `--tooltip-foreground` tokens (both themes) with a contrast pair in `design-tokens.test.ts`; #209 had none.
- Not run: one overlap of two parallel vitest runs timed out 5 s tests during implementation; every clean run passes.

**Verdict: PASS**
