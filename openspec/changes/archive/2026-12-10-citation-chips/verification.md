## Checks Run

Run from `frontend/` in this session, on HEAD `291cce3`.

- `npm run lint` (oxlint) -> clean
- `npx tsc -b` -> exit 0
- `npm run build` -> built in 3.88s
- `npm test` (vitest) -> 594 passed (594) on the final run. An earlier full run had 2 failures (`new-chat.dom`, `scope.dom`) while a dev server and other worktrees' jobs were running; both passed alone, and the full suite then passed. Machine-load flakiness, not baselined on main
- `npm ls remark-parse unified` -> one copy each (`remark-parse@11.0.0`, `unified@11.0.5`), deduped with react-markdown's
- Parse cost (vitest, node env, 20 markers, ~2,000 words / 11.8k chars, one call per growing prefix, 300 calls): full parse median 12 to 31 ms across two runs, p95 72 to 88 ms (over the 5 ms limit, so the parse now runs only once the answer completes); streaming scan median 0.017 ms, p95 0.029 ms. Machine was under load; indicative only
- `openspec validate citation-chips` -> valid
- `openspec validate --all` -> 27 passed, 0 failed

Scenario coverage (`chat/` unless noted):

| Scenario | Test |
| --- | --- |
| Answer with citations | `citationChips.test.tsx` "renders each marker ... numbered Source N link"; `Citations.test.tsx` "one card per source with its number, title, locator and a chevron" |
| Chip opens its card | `chip-open.dom.test.tsx` "activating a chip opens its card and scrolls it into view", keyboard-only test; `citations.dom.test.tsx` aria-expanded toggle |
| Restored chat with passages | `citationChips.test.tsx` "restored answer that kept its passages"; `restore.test.tsx` |
| Chat saved before passages | `citationChips.test.tsx` ids null / absent; `Citations.test.tsx` "title and locator only"; `restore.test.tsx` |
| Invented marker | `citationChips.test.tsx` "leaves a marker the model invented as plain text" |
| Source no longer indexed | `Citations.test.tsx`; `restore.test.tsx` |
| Abstention shows no sources | `Citations.test.tsx` "renders nothing for an empty list"; `thread.aui.test.tsx` abstained case |

No scenario is uncovered.

## Confirms

Markers render as numbered "Source N" chips (numbered by first use, code skipped), matched by `id`; cards replace `<details>` with `aria-expanded`; a chip opens and scrolls to its card; the per-message rule handles live, restored, pre-#218 and invented-marker cases. Not db-change, not answer-quality-change: no eval or drift check applies.

While streaming, numbers come from a plain scan (a `[cN]` in code is counted), so a number can shift once at completion if the model puts a marker in code.

Not verified here: a real-browser pass (light and dark, keyboard focus, scroll, restored chat, chat saved before #218). That is the owner's. Router behaviour on a hash change is unchecked (the chip avoids it with `preventDefault`).

## Deviation

- Added `remark-parse` and `unified` to `frontend/package.json` (already in the lockfile via react-markdown) so numbering uses the same parse as rendering.
- Chip tooltip skipped: #213 is not merged. `CitationView` carries title and locator and the chip receives them as props.
- Hover/focus behaviour beyond the spec: activating a chip also moves focus to its card.

## Verdict

PASS
