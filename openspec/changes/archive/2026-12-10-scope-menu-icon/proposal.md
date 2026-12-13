Issue: #222

Depends on #209 (PR #215): its narrow header and the "Theme switch" requirement this change modifies. Execution starts after #215 merges and `main` is merged into this branch once.

## Why

At narrow widths the chat header wraps, because the scope switcher keeps its full text label. With #209 that becomes a second row holding only the switcher.

## What Changes

- Below `sm` (640 px), `chat/ScopeMenu.tsx`'s trigger shows only its icon, and the chat header becomes one row: title, scope icon, then theme toggle. The second row disappears for chats. The title truncates, and the icon and toggle stay on the first row.
- The accessible name stays "Search scope: …" in both states, and activating the icon opens the same menu.
- Pages with a page action keep #209's second row unchanged.
- Conditional, depending on what is on `main` when execution starts:
  - If #213 has merged, the collapsed trigger gets a tooltip that repeats the trigger's name (e.g. "Search scope: All documents", or "Search scope: Handbook" when a collection is selected), and a cut-off chat title uses #213's cut-off-text tooltip.
  - If #213 hasn't merged, #213 adds them. Its plan carries the matching note.
- Spec delta: MODIFIED `app-shell` "Theme switch" (from #209), adding the narrow chat header.

## Confirmed Low-Risk

One frontend component and the chat header layout. No retrieval, prompt, API, persistence or auth change. Answer quality: No.

## Impact

- `frontend/src/chat/ScopeMenu.tsx`, `frontend/src/chat/ScopedChat.tsx` and the chat header from #209, with their tests
- `openspec/specs/app-shell/spec.md` (via the delta)
