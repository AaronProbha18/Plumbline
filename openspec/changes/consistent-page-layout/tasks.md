## 1. Shared layout

- [x] 1.1 Add `shell/PageHeader.tsx` (`PageHeader` with title, optional description and action; `PageBody` with the content padding), copied from the Unanswered page's classes, and move Unanswered onto it with no visual change. Test: one `h1`, the header bar has the bottom border and `px-4 md:px-10` padding, and the description and action render only when given.

## 2. Pages

- [x] 2.1 Documents uses `PageHeader` with "N documents. Plumbline answers only from these." and `PageBody`; content keeps `max-w-[44rem]`, left-aligned. Existing upload, search, filter and delete tests still pass; add a test that the page renders through `PageHeader` with exactly one `h1`.
- [x] 2.2 Connectors uses `PageHeader` (its existing description) and `PageBody`; content keeps `max-w-6xl`, left-aligned. Existing tests still pass; add a test that the page renders through `PageHeader` with exactly one `h1`.
- [x] 2.3 Check all three pages below 768 px and at 1440 px: same title position, size and weight, 16 px / 40 px side padding, visible focus rings, 4.5:1 text contrast in light and dark. Record the result in `verification.md`.

## 3. Guide

- [ ] 3.1 `docs/guides/frontend-development-guide.md` §6: one line saying content pages use `PageHeader` and `PageBody`; the chat and first-run screens do not.
