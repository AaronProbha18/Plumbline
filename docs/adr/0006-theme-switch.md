# ADR 0006: Theme switch and token palette

## Status

Accepted. Introduced by the `theme-tokens-and-switch` change (issue #209).
It replaces the frontend guide's rule "dark mode follows the OS" (§6).

## Context

The tokens were shadcn neutrals as `oklch()` values, with dark mode only
through `@media (prefers-color-scheme: dark)` and no switch. The guide
told contributors not to add a `.dark` class toggle without an ADR. A spike
measured three failures against that palette: the field edge on the page at
1.26:1 (light), destructive text on `destructive/10` at 4.39:1 (light) and on
`destructive/20` at 3.16:1 (dark). The design board "Theme" supplies a new
palette and asks for a system, light and dark choice.

## Decision

- **`data-theme` on `<html>`.** The dark tokens live in
  `:root[data-theme="dark"]`, and `@custom-variant dark` points Tailwind's
  `dark:` variant at the same attribute, so the tokens and the `dark:`
  utilities cannot disagree. The attribute is always `light` or `dark`.
- **An inline script chooses it.** A classic script in `index.html` runs
  before the app bundle. It reads the stored choice, resolves "system"
  through `matchMedia('(prefers-color-scheme: dark)')`, sets the attribute,
  and follows OS changes while the choice is system. The first paint is
  already in the right theme, so there is no flash.
- **Hex tokens, as given by the board.** The palette is stored as hex
  values, not converted to `oklch()`, so the values in the design and in
  `index.css` can be compared by eye. Every text pair meets 4.5:1 and every
  non-text part (field edge, focus ring) meets 3:1 in both themes, checked
  by `design-tokens.test.ts`.
- **System is the default.** With no stored choice, or with storage missing
  or blocked, the theme follows the OS.
- **The choice is stored per browser** in `localStorage` under
  `plumbline.theme` (`system`, `light` or `dark`). It is not sent to the
  backend and does not follow the person to another browser.

## Consequences

- The `prefers-color-scheme` media block is gone. Anything that needs the
  scheme in CSS uses the tokens or `dark:`, never a media query.
- The theme is chosen by script, so a page served without the inline script
  renders light until the app mounts.
- Two places resolve "system": the inline script and `shell/theme.ts`. They
  agree through the `data-theme-choice` attribute, which holds the choice for
  the session.
- A change to the palette is a change to `index.css` and a re-run of the
  contrast test, in both themes.
