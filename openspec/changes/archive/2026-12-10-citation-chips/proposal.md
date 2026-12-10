Issue: #208

Depends on #209 (PR #215, its theme tokens) and #218 (PR #219, stored citation `id` and `text`). Execution starts after both merge and `main` is merged into this branch once.

## Why

The answer shows `[c1]` as plain text, and its sources sit in a `<details>` list below it (`chat/Citations.tsx`), so readers can't tell which claim a source supports.

## What Changes

- `[cN]` markers in an answer render as small numbered chips (1, 2, … in order of first use), each a link named "Source N" to its card, never the raw id. Markers are matched to the message's citations by `id`.
- The sources area shows one card per source with its number, title, locator and a chevron. Activating a chip opens its card and scrolls it into view. Activating a card expands it to the passage, with `aria-expanded` kept correct.
- `indexed === false` cards show "Source no longer indexed".
- **The rule is decided per message, not per marker:**
  - If any of the message's citations has an `id` (a live answer, or one saved after #218), a marker with no matching citation renders as plain text. This covers the model inventing a number.
  - If none of its citations has an `id` (a chat saved before #218), the markers aren't shown at all, and the cards show title and locator only, with no expansion. Those chats stay in people's databases indefinitely, so a raw `[c1]` would be permanent.
- This builds the cards on top of #218's minimal `Citations.tsx` change.
- Spec delta: `chat-ui`, "Citations with answers".

## Confirmed Low-Risk

Frontend rendering only. The citation data, the stream and the stored shape are unchanged (#218 owns those). No retrieval, prompt, API, persistence or auth change. Answer quality: No.

## Impact

- `frontend/src/components/assistant-ui/elements/markdown-text.tsx`, `frontend/src/components/assistant-ui/elements/thread.aui.tsx`
- `frontend/src/chat/Citations.tsx` and its tests
- `openspec/specs/chat-ui/spec.md` (via the delta)
