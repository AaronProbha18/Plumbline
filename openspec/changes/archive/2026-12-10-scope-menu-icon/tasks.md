Execution starts after #215 (#209) merges and `main` is merged into this branch once.

## 1. Narrow chat header

- [x] 1.1 Below 640 px, `ScopeMenu`'s trigger shows only its icon, keeps the name "Search scope: …", and opens the same menu. Tests for the name and opening
- [x] 1.2 Below 640 px, the chat header is one row: title (truncated), scope icon, theme toggle, with no second row. Pages with a page action keep #209's second row. Tests at 360 px with a long chat title (icon and toggle on the first row), and for a page with an action
- [x] 1.3 Conditional: if #213 is on `main`, the collapsed trigger gets a tooltip that repeats the trigger's name (e.g. "Search scope: All documents", or "Search scope: Handbook" when a collection is selected), and the truncated title gets the cut-off-text tooltip. If it isn't, record the skip in `verification.md` (#213's plan has the matching note). Done after #213 (PR #226) merged: `ScopeMenu` trigger wrapped in `WithTooltip`; the title already had `CutOffTooltip` from #226
