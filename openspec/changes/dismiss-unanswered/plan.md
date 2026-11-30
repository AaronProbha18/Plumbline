## Task
3.2 Dismiss action per row; "Marked wrong" rows ask for a reason (Fixed, Not a real problem, Other) with an optional note before dismissing. Tests for both row kinds, accessible names and focus.

## Scope
- `DismissControl` per row: refused rows dismiss at once; Marked wrong rows open a native form (fieldset radios, required; optional note, max 500), focus to the first radio, Cancel returns focus to the button. `UnansweredView` takes `onDismiss`; the page passes the hook's `dismiss`. Guide read: frontend guide s4-s7; a11y bullet updated.

## Not in scope
- Dismissed filter, Restore, sidebar count refresh and contrast pair test (3.3).

## Files
| File | Change |
| --- | --- |
| frontend/src/unanswered/UnansweredPage.tsx | DismissControl, onDismiss, row key by id |
| frontend/src/unanswered/UnansweredPage.test.tsx | static markup test, new prop |
| frontend/src/unanswered/unanswered.dom.test.tsx | new: both row kinds, required reason, focus |
| docs/guides/frontend-development-guide.md | Unanswered a11y bullet |

## Tests
- Spec scenarios "Dismiss leaves list" and "Marked wrong needs a reason"; names and focus (jsdom).

## Checks to run
- `npm run lint && npm run build`; `npm test`

## Risks / Questions
- none
