Issue: #213

Depends on #209 (PR #215): theme tokens, and `shell/ThemeToggle.tsx`. Execution starts after #215 merges and `main` is merged into this branch once.

## Why

Tooltips flash with no delay, each icon button has its own provider, the popup style doesn't match the design, native `title=` attributes still exist, and many icon-only buttons and cut-off texts have no tooltip at all.

## What Changes

- One provider at the app root, with a 500 ms delay and instant hand-off between neighbouring triggers. The per-button providers in `tooltip-icon-button.tsx` and the 200 ms override in `Sidebar.tsx` go.
- The tooltip opens on hover and keyboard focus, closes on Esc, blur and pointer leave, and never opens on touch.
- Style uses #209's tokens: an inverse pill, 13 px, 6×10 px padding, radius 8, max 240–280 px, two lines at most, an arrow, on top by default.
- Every icon-only button in #213's table gets a tooltip with the same words as its `aria-label`, and the `aria-label` stays the name. That includes the sidebar collapse button in both states and `ThemeToggle.tsx` (#209), whose name stays "Dark theme" while its tooltip is open.
- Cut-off text (chat titles, the chat header title, document titles, starter-question text and source) gets a tooltip only when it is actually cut off.
- Disabled controls say why: Send says "Type a question to send", and Re-check all says "No open questions" or "A re-check is already running". The trigger must receive hover and focus while the button is disabled: a focusable wrapper, or `aria-disabled` in place of `disabled`, checked by test.
- The model status pill shows its reason in a tooltip in place of the native `title`. No `title=` attribute is left in the rendered DOM.
- Conditional, depending on what is on `main` when execution starts:
  - The citation chip (#208) shows `<document title> · <locator>` (e.g. "Handbook · p. 2"). Both values are passed into the chip, never looked up inside the tooltip.
  - The toast × (#212) shows "Dismiss".
  - Whichever lands second adds the tooltip. #208's and #212's plans carry the matching note, and a skipped item is recorded in `verification.md`.
- Two guard tests: every icon-only `<button>` has a tooltip matching its `aria-label`, and no rendered element has a `title` attribute.
- Spec delta: an ADDED "Tooltips" requirement in `app-shell`.

## Confirmed Low-Risk

Frontend presentation only. No retrieval, prompt, API, persistence or auth change. Answer quality: No.

## Impact

- `frontend/src/components/ui/tooltip.tsx`, `frontend/src/components/assistant-ui/elements/{tooltip-icon-button,thread.aui,markdown-text}.tsx`
- `frontend/src/shell/{Sidebar,SidebarDrawer,ThemeToggle,AppShell}.tsx`, `frontend/src/conversations/ChatList.tsx`, `frontend/src/chat/ChatHeader.tsx`
- `frontend/src/collections/RowMenu.tsx`, `frontend/src/documents/DocumentList.tsx`, `frontend/src/feedback/FeedbackControls.tsx`, `frontend/src/unanswered/UnansweredPage.tsx`
- `openspec/specs/app-shell/spec.md` (via the delta)
