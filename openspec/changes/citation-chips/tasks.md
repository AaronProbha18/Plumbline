Execution starts after #215 and #219 merge and `main` is merged into this branch once (no rebase).

## 1. Chips and cards

- [x] 1.1 Render `[cN]` markers as numbered chips ("Source N" links, numbered by first use) matched by citation `id`. The rule is decided per message: if any citation has an `id`, an unmatched marker stays plain text; if none has one, markers are hidden. Tests: live answer, invented marker, and a pre-#218 chat built from the old response shape with no `id` or `text`
  - Note (#218): restore returns `id` as `null` (not absent) for answers saved before passages were kept, so "no citation has an `id`" must test `c.id == null`.
- [ ] 1.2 Source cards (number, title, locator, chevron) replace the `<details>` list in `Citations.tsx`. A card expands to its passage with `aria-expanded`, a text-less card doesn't expand, and `indexed === false` shows "Source no longer indexed". Tests for each
- [ ] 1.3 Activating a chip opens its card and scrolls it into view. Test, plus a keyboard-only pass over chips and cards

If #213 has merged, the chip gets its tooltip "<document title> · <locator>" (e.g. "Handbook · p. 2"), with both values passed into the chip, not looked up in the tooltip.
