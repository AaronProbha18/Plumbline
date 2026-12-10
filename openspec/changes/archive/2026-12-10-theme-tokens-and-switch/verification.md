# Verification: theme-tokens-and-switch

## Task 1.1: failing contrast checks before tokens

`npm test -- design-tokens` in `frontend/`, run on today's tokens (shadcn neutrals, `prefers-color-scheme` dark block). `destructive/10` (light) and `destructive/20` (dark) are composited over `--background` in linear light as the muted value (see the correction below: browsers blend in gamma space). 4 of 12 tests fail, the other 8 pass:

```text
 ❯ src/design-tokens.test.ts (12 tests | 4 failed)
     × meets WCAG AA (4.5:1) for every text/background pair in light mode
     × meets WCAG AA (4.5:1) for every text/background pair in dark mode
     × meets 3:1 for every non-text part (field edge, focus ring) in light mode
     × meets 3:1 for every non-text part (field edge, focus ring) in dark mode

light AA:      --destructive on --destructive-muted: expected 4.388249731289183 to be greater than or equal to 4.5
dark AA:       --destructive on --destructive-muted: expected 3.155590310909468 to be greater than or equal to 4.5
light non-text: "--input on --background: 1.26", "--input on --card: 1.26"
dark non-text:  "--input on --background: missing", "--input on --card: missing"
```

The three measured failures reproduce: field edge on page 1.26:1 (light), destructive text on `destructive/10` 4.39:1 (light), destructive text on `destructive/20` 3.16:1 (dark). Dark `--input` is `oklch(1 0 0 / 15%)`, which the parser skips, so it reads "missing" rather than a ratio. `--ring` on `--background` passes 3:1 in both schemes.

### Correction: browsers blend in gamma-encoded sRGB

The commit's test blended in linear light because that reproduced the spike's 4.39:1 and 3.16:1. Browsers composite translucent colours in gamma-encoded sRGB, so those two figures are not what a person sees. Recomputed with a gamma blend (today's `oklch()` tokens, over `--background`):

| Pair | Linear light (test at that commit, spike) | Gamma blend (browser) | Verdict |
| --- | --- | --- | --- |
| light, `--destructive` on `destructive/10` | 4.39:1 | 3.99:1 | fails 4.5:1 |
| dark, `--destructive` on `destructive/20` | 3.16:1 | 5.30:1 | passes 4.5:1 |

So the light failure is real and worse than the spike said, and the dark failure was an artefact of the blend. Opaque figures are unaffected: field edge on page and on surface stays 1.26:1 (light). The helper in `design-tokens.test.ts` that blended in linear light was removed by 2.1, and the blend added later for translucent danger surfaces is gamma.

### Translucent danger surfaces after the palette (gamma blend)

Text on each `bg-destructive/<n>` surface in `src`, over the page and over a card:

| Surface | Text | Over page | Over card |
| --- | --- | --- | --- |
| light, thread error `/10` | `--destructive` | 5.39:1 | 5.57:1 |
| light, destructive button hover `/20` | `--destructive` | 4.54:1 | 4.68:1 |
| light, Unanswered Dismiss hover `/5` | `--foreground` | 15.35:1 | 15.87:1 |
| dark, thread error `dark:/5` | `--destructive` | 7.37:1 | 6.80:1 |
| dark, destructive button hover `/20` | `--destructive` | 5.61:1 | 5.12:1 |
| dark, Unanswered Dismiss hover `/5` | `--foreground` | 15.52:1 | 14.31:1 |

The destructive button's resting surface was `/10` (light) and `dark:/20`, and its dark hover was `dark:/30`, which measured 4.48:1 over the page and 4.12:1 over a card and failed. The button now uses the opaque `bg-destructive-muted` (5.75:1 light, 6.54:1 dark, a PAIRS entry) with `hover:bg-destructive/20` in both schemes, which removes the three `dark:` background variants.

### Note on commit ced5a01

Commit ced5a01 fails 2 tests (two `design-tokens.test.ts` checks read the new `text-` size names as colours). 90f66d4 fixes it. History is left as is because the PR is squash-merged.

## Task 5.1: manual browser check

Owner-verified on 2026-12-10 with `npm run dev`. All seven steps passed:

1. The switch toggles in both themes, in a chat and on another page.
2. Reloading shows no flash, with or without a stored key.
3. With no stored key, the app follows an OS theme change while open.
4. At 360px the switch stays on the title row.
5. The focus ring shows on the switch.
6. Under reduced motion the knob jumps and does not slide.
7. The #187 toast and the destructive button hover read correctly in both themes.

The knob stays `bg-primary`, a neutral knob in each theme, by the owner's decision.

## Checks Run

Run on 2026-12-10 in `D:\PROJECTS\Plumbline-209` at the head of `feat/209-theme-tokens-switch`, after task 5.1 was recorded and re-run after the review fixes (unused `readTheme` removed, user guide section, ADR 0003 note). `npx tsc -b` also exits 0.

| Command | Result |
| --- | --- |
| `npm run lint` (frontend/) | exit 0, no findings |
| `npm run build` (frontend/) | exit 0; only the existing chunk-size warning |
| `npm test` (frontend/) | exit 0, 66 files, 558 tests passed |
| `openspec validate --all` | exit 0, 27 passed, 0 failed, includes `change/theme-tokens-and-switch` |
| `python scripts/check_links.py` | exit 0, links ok (460 files) |
| `mkdocs build --strict` | exit 0 |

No `db-change` or `answer-quality-change` label, so no drift check or eval applies.

## Confirms

Scenario coverage for the app-shell "Theme switch" requirement:

| Scenario | Covered by |
| --- | --- |
| Follows the OS by default | `themeSwitch.dom.test.tsx`: inline script "shows the OS scheme when no theme is stored"; switch "follows the OS while no theme is stored" |
| Follows an OS change | same two tests, which change the OS scheme while open |
| Toggle away from the OS and remember it | "stores the theme when it moves away from the OS ..."; `theme.test.ts` `saveTheme` |
| Toggle back to the OS | "... removes the key when it moves back, and follows the OS again" |
| No flash on load | "applies a stored theme over the OS scheme" and "shows the stored theme after a reload", which run the real inline script. jsdom cannot see first paint, so "no flash" rests on the owner's browser check (task 5.1) |
| Storage blocked | "follows the OS when storage throws on access"; "still toggles for the session when storage is blocked"; `theme.test.ts` blocked-storage tests |
| Name, state and keyboard | "reads checked when the theme is dark ...", "toggles with Space and with Enter", "keeps its accessible name when the tooltip opens", "hides its icons from assistive technology" |
| Reduced motion | "slides the knob over 150ms and not at all under reduced motion", which asserts the classes. The real behaviour is the owner's browser check |

Other proofs:

- Contrast: `design-tokens.test.ts` passes every 4.5:1 text pair and the 3:1 non-text group in both schemes, plus the translucent danger surfaces and the destructive button's four combinations. The destructive button ratios are 5.75 and 6.54 resting, and 4.54 and 5.61 hover over the page.
- Type scale: the guard finds no `text-[<n>px]` in `src`, and `src/lib/utils.test.ts` shows `cn` keeps a size and a text colour together.
- Docs: ADR 0006 and guide section 6 describe the light and dark header switch.

Gaps:

- Layout at 360px and the first-paint flash are asserted by structure and classes only, then confirmed by the owner in the browser (task 5.1, 2026-12-10).
- The gamma-blend figures come from the test's own blend, not a browser measurement.

## Deviation

- The switch lives in the page headers at the right, not in the sidebar footer as the first plan said. Issue #209, the proposal, spec, tasks, ADR and guide were amended to match. The narrow-width collapse of the scope switcher is split to #222.
- Pre-change danger figures are 3.99:1 (light) and 5.30:1 (dark, passes), not the spike's 4.39:1 and 3.16:1 (see the correction above).
- `--warning-border` is a decorative edge and is not held to 3:1 (owner approved).
- Destructive button: `bg-destructive-muted` at rest and `bg-destructive/20` on hover replace the translucent destructive button backgrounds (owner approved).
- Commit ced5a01 fails 2 tests, fixed by 90f66d4. Left as is because the PR is squash-merged.

## Verdict

PASS
