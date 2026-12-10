Execution starts after #215 (#209) merges and `main` is merged into this branch once.

## 1. Component

- [x] 1.1 `tooltip.tsx`: one root provider (500 ms, instant hand-off), #209 style tokens, not on touch, closes on Esc, blur and pointer leave. Remove the per-button providers and the `Sidebar.tsx` 200 ms override. Tests for timing, hand-off, open and close, and touch

## 2. Call sites

- [x] 2.1 Icon-only buttons from #213's table, plus sidebar collapse in both states and `ThemeToggle.tsx` (name stays "Dark theme" while the tooltip is open). Tests
- [ ] 2.2 Cut-off text (chat titles, chat header title, document titles, starter-question text and source): a tooltip only when cut off. Tests for cut off and fits
- [ ] 2.3 Disabled reasons: confirm where Send's disabled state comes from; make the trigger receive hover and focus while disabled (a focusable wrapper, or `aria-disabled`); Send and Re-check all texts. Tests that hover and focus reach the disabled control
- [ ] 2.4 Model status pill and starter-question source: a tooltip in place of the native `title`. Tests
- [ ] 2.5 Conditional: citation chip `<document title> · <locator>` (values passed in, not looked up) if #208 is on `main`; toast × "Dismiss" if #212 is. Skipped items are recorded in `verification.md`

## 3. Guards

- [ ] 3.1 Guard tests: every icon-only `<button>` has a tooltip matching its `aria-label`, and no rendered element has a `title` attribute
- [ ] 3.2 Frontend guide (`docs/guides/frontend-development-guide.md`, AGENTS.md rule 7): use the shared tooltip, never a native `title=`; the 500 ms delay with instant hand-off; a disabled control gets a tooltip saying why; what the two guard tests catch. `python scripts/check_links.py` passes

If #222 has merged, its collapsed scope switcher is an icon-only button: give it a tooltip that repeats its name, e.g. "Search scope: All documents" (it follows the current scope, the same as its `aria-label`).
