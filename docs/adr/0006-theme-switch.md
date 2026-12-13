# ADR 0006: Theme switch and token palette

## Status

Accepted. Introduced by the `theme-tokens-and-switch` change (issue #209).
It replaces the frontend guide's rule "dark mode follows the OS" (§6).

## Context

The tokens were shadcn neutrals as `oklch()` values, with dark mode only
through `@media (prefers-color-scheme: dark)` and no switch. The guide
told contributors not to add a `.dark` class toggle without an ADR. A spike
measured the field edge on the page at 1.26:1 (light) and destructive text on
`destructive/10` at 4.39:1 (light) and on `destructive/20` at 3.16:1 (dark).
Those two danger figures blended in linear light. A browser blends in
gamma-encoded sRGB, which gives 3.99:1 in light (a failure) and 5.30:1 in dark
(a pass). The design board "Theme" supplies a new
palette and asks for a switch between light and dark.

## Decision

- **`data-theme` on `<html>`.** The dark tokens live in
  `:root[data-theme="dark"]`, and `@custom-variant dark` points Tailwind's
  `dark:` variant at the same attribute, so the tokens and the `dark:`
  utilities cannot disagree. The attribute is always `light` or `dark`.
- **An inline script chooses it.** A classic script in `index.html` runs
  before the app bundle. It reads the stored theme, falls back to the OS
  scheme through `matchMedia('(prefers-color-scheme: dark)')`, sets the
  attribute, and follows OS changes while no theme is stored or chosen. The
  first paint is already in the right theme, so there is no flash.
- **Hex tokens, as given by the board.** The palette is stored as hex
  values, not converted to `oklch()`, so the values in the design and in
  `index.css` can be compared by eye. Every text pair meets 4.5:1 and every
  non-text part (field edge, focus ring) meets 3:1 in both themes, checked
  by `design-tokens.test.ts`.
- **A light/dark switch in every page header, following the OS by default.**
  The switch is a `role="switch"` named "Dark theme" at the right of the
  chat header (right of the scope switcher) and of the page header (right of
  the page action). With no stored theme the OS is followed and keeps being
  followed. There is no third "system" value to pick.
- **The theme is stored per browser, and only when it differs from the OS.**
  The key is `plumbline.theme` in `localStorage`, with the value `light` or
  `dark`, or absent. A toggle to the scheme the OS already shows removes the
  key, so the person is back to following the OS; a toggle to the other
  scheme stores it. Nothing is sent to the backend, and the choice does not
  follow the person to another browser.

## Consequences

- The `prefers-color-scheme` media block is gone. Anything that needs the
  scheme in CSS uses the tokens or `dark:`, never a media query.
- The theme is chosen by script, so a page served without the inline script
  renders light until the app mounts.
- Two places set the theme: the inline script and `shell/theme.ts`. They
  agree through the `data-theme-pinned` attribute, which is present while
  the OS is not followed. The attribute, not storage, decides, so a session
  with blocked storage still holds the person's choice against an OS change.
- A change to the palette is a change to `index.css` and a re-run of the
  contrast test, in both themes.
