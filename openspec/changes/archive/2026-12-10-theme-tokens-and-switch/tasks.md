## 1. Contrast test first

- [x] 1.1 `design-tokens.test.ts`: the parser reads hex values as well as `oklch()`, and the dark block from `:root[data-theme="dark"]` (keep reading the `prefers-color-scheme` block until 2.1 removes it). Add a 3:1 non-text group: `--input` on `--background` and on `--card`, `--ring` on `--background`, in both schemes. Add danger text pairs (`--destructive` on `--destructive-muted`). Run it against today's tokens, using today's `destructive/10` (light) and `destructive/20` (dark) composited as the muted value, and show it failing at 1.26:1 and on the danger pair (the spike figures 4.39:1 and 3.16:1 were linear-light blends; see verification.md). Record the output in `verification.md`. Test: `npm test -- design-tokens` in `frontend/`.

## 2. Tokens and switch

- [x] 2.1 `index.css`: the board palette as hex, mapped as in the proposal. Dark block becomes `:root[data-theme="dark"]`, add `@custom-variant dark (&:where([data-theme=dark], [data-theme=dark] *))`, add the new tokens to `@theme inline`. Remove the old `prefers-color-scheme` branch from the parser. Re-measured pairs cover the #187 toast and Sidebar marker (`--warning` on `--warning-muted`, `--warning-border` used as a border) in both schemes, with no change to those components. Every 4.5:1 pair and 3:1 check passes. Test: `npm test -- design-tokens`.
- [x] 2.2 `index.html`: inline script before the app bundle reads `plumbline.theme` (try/catch; `light` or `dark`, anything else is no choice), falls back to `matchMedia('(prefers-color-scheme: dark)')`, sets `document.documentElement.dataset.theme`, and listens for OS changes only while no theme is stored or chosen. `shell/theme.ts` (pattern from `collapsed.ts`): read, write and remove the stored theme, remove the key when a toggle matches the OS, `useTheme()` toggle. Unit tests for read/write/remove with blocked storage and for the match-the-OS rule.
- [x] 2.3 `ThemeToggle.tsx` and the headers: a `role="switch"` named "Dark theme" (60x34 pill, 26px knob, sun and moon icons, 150ms slide, none under reduced motion, `--ring` focus ring) in a tooltip describing the action, at the right of `ChatHeader` (right of the scope switcher) and `PageHeader` (right of the action), sharing the title's row so it stays on the first row at narrow widths. The sidebar has no theme control. Tests covering the app-shell "Theme switch" scenarios.

## 3. Type scale

- [x] 3.1 Add the 30/24/18/15/14/13/12 scale as `--text-*` theme tokens and replace every `text-[11px]`/`[13px]`/`[15px]`/`[22px]`/`[28px]` in the files listed in the proposal (11px maps to the 12 step). Add a guard to `design-tokens.test.ts` that no `text-[<n>px]` remains in `src`. The no-colour-literal test still passes.

## 4. Docs

- [x] 4.1 `docs/adr/0006-theme-switch.md` records the decisions made in triage: `data-theme` on `<html>`, with the inline script choosing light or dark from the stored theme or the OS; hex tokens as given by the board; the OS followed while no theme is stored, and a toggle that matches the OS removing the stored key; the theme stored per browser in `localStorage`. It replaces "dark mode follows the OS". `docs/guides/frontend-development-guide.md` section 6: hex tokens, the theme switch and `@custom-variant dark`, the 3:1 non-text group, the type scale. `python scripts/check_links.py`.

## 5. Verify

- [x] 5.1 Frontend lint, typecheck and tests, `openspec validate theme-tokens-and-switch`. Manual: cycle the control in each scheme, reload with each choice and look for a flash, check that the #187 toast reads in both themes. Record in `verification.md`.
