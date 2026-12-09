## 1. Contrast test first

- [x] 1.1 `design-tokens.test.ts`: the parser reads hex values as well as `oklch()`, and the dark block from `:root[data-theme="dark"]` (keep reading the `prefers-color-scheme` block until 2.1 removes it). Add a 3:1 non-text group: `--input` on `--background` and on `--card`, `--ring` on `--background`, in both schemes. Add danger text pairs (`--destructive` on `--destructive-muted`). Run it against today's tokens, using today's `destructive/10` (light) and `destructive/20` (dark) composited as the muted value, and show it failing at 1.26:1 and on the danger pair (the spike figures 4.39:1 and 3.16:1 were linear-light blends; see verification.md). Record the output in `verification.md`. Test: `npm test -- design-tokens` in `frontend/`.

## 2. Tokens and switch

- [x] 2.1 `index.css`: the board palette as hex, mapped as in the proposal. Dark block becomes `:root[data-theme="dark"]`, add `@custom-variant dark (&:where([data-theme=dark], [data-theme=dark] *))`, add the new tokens to `@theme inline`. Remove the old `prefers-color-scheme` branch from the parser. Re-measured pairs cover the #187 toast and Sidebar marker (`--warning` on `--warning-muted`, `--warning-border` used as a border) in both schemes, with no change to those components. Every 4.5:1 pair and 3:1 check passes. Test: `npm test -- design-tokens`.
- [x] 2.2 `index.html`: inline script before the app bundle reads `plumbline.theme` (try/catch), resolves `system` via `matchMedia('(prefers-color-scheme: dark)')`, sets `document.documentElement.dataset.theme`, and listens for OS changes while the choice is system. `shell/theme.ts` (pattern from `collapsed.ts`): read/write the choice, apply it, `useTheme()` cycle. Unit tests for read/write with blocked storage and the cycle order.
- [x] 2.3 `Sidebar.tsx`: theme control next to Docs (icon button with an accessible name naming the current choice, `Tip` when collapsed) that cycles system -> light -> dark. Test in `Sidebar.test.tsx` covering the app-shell "Theme switch" scenarios.

## 3. Type scale

- [x] 3.1 Add the 30/24/18/15/14/13/12 scale as `--text-*` theme tokens and replace every `text-[11px]`/`[13px]`/`[15px]`/`[22px]`/`[28px]` in the files listed in the proposal (11px maps to the 12 step). Add a guard to `design-tokens.test.ts` that no `text-[<n>px]` remains in `src`. The no-colour-literal test still passes.

## 4. Docs

- [x] 4.1 `docs/adr/0006-theme-switch.md` records the decisions made in triage: `data-theme` on `<html>`, with the inline script choosing light or dark for "system"; hex tokens as given by the board; system as the default; the choice stored per browser in `localStorage`. It replaces "dark mode follows the OS". `docs/guides/frontend-development-guide.md` section 6: hex tokens, the theme switch and `@custom-variant dark`, the 3:1 non-text group, the type scale. `python scripts/check_links.py`.

## 5. Verify

- [ ] 5.1 Frontend lint, typecheck and tests, `openspec validate theme-tokens-and-switch`. Manual: cycle the control in each scheme, reload with each choice and look for a flash, check that the #187 toast reads in both themes. Record in `verification.md`.
