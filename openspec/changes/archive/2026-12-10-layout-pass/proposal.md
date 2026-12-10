Issue: #210

Depends on #209 (PR #215, open): the type scale and colours come from its tokens. Execution starts after #215 merges and `main` is merged into this branch once.

## Why

The shell and four pages don't match the new design (boards "Component · Sidebar", "Documents · collections, upload error", "Unanswered questions", "Connectors and quality", "Chat · new chat with starter questions", page "App (new theme)" in the design artifact linked from #210): undersized labels, hover-only actions, two uploaders, a native select, and a mobile bar holding only the menu button.

## What Changes

- **Shell:** sidebar group labels (`shell/Sidebar.tsx:58`, `:155`) and the Chats heading (`conversations/ChatList.tsx`) use #209's type scale; no `text-[Npx]` below the scale's minimum. Chat-row actions stay visible on hover, keyboard focus and touch (`ChatList.tsx:108` already has `group-focus-within`, `group-hover` and `pointer-coarse`; this pins it with a test). The inline chat-delete confirmation (`ChatList.tsx:77`) gets more room; layout only.
- **Answers:** copy, regenerate and feedback show on every completed answer, not only the last (`thread.aui.tsx:308`, `autohide="not-last"`), visible on hover, keyboard focus and touch.
- **Documents:** one upload entry (header button plus a compact drop strip) instead of two uploaders; collection Rename and Delete as proper buttons, Delete in the danger style (`collections/CollectionActions.tsx:68-71`); collection chips in each table row.
- **Unanswered:** no empty space above the list; the date range (`unanswered/UnansweredPage.tsx:194`) uses the app's own select instead of a native `<select>`, same four options; the success colour is reserved for a now-answered result, and a row's inline "Still not answered" stays neutral.
- **Connectors:** a measured card shows each metric against the 0.80 mark; an unmeasured card shows one next step (the eval command); callouts lose their left border.
- **Mobile:** below `md`, no bar holds only the menu button (`shell/SidebarDrawer.tsx:17`), and the app name stays visible.
- Spec deltas: `chat-ui` (message-action visibility, drop-to-upload), `saved-conversations` (chat-row action visibility), `app-shell` (narrow window).

**Overlap, kept out on purpose:**
- **#209 (theme switch, PR #215)** puts a light/dark switch at the right of every page header. Below 640px (`sm`) the page action and the scope switcher move to a second row, so the switch stays on the title row at 360px. This change builds on that header layout and does not undo it.
- **#213 (tooltips)** adds tooltips to chat rename and delete, document delete and the Open menu button. This change keeps every `aria-label` as it is and adds no tooltips. If it moves the menu button, #213 puts the tooltip wherever the button ends up.
- **#212 (toasts)** turns the Re-check all summary, the Connectors re-check result and delete outcomes into toasts. This change leaves those messages as they are. The per-row "Still not answered" result (`UnansweredPage.tsx:233`) stays inline and neutral; there is no inline now-answered state, and #212 makes that one a toast.

## Confirmed Low-Risk

Frontend layout and visibility only. No retrieval, prompt, connector, API, persistence or auth change: per-metric scores and the eval command already arrive from `/quality`. Answer quality: No.

## Impact

- `frontend/src/shell/{Sidebar,SidebarDrawer,AppShell}.tsx`, `frontend/src/conversations/ChatList.tsx`
- `frontend/src/components/assistant-ui/elements/thread.aui.tsx`
- `frontend/src/documents/DocumentsPage.tsx`, `frontend/src/documents/DocumentList.tsx`, `frontend/src/collections/CollectionActions.tsx`
- `frontend/src/unanswered/UnansweredPage.tsx`
- `frontend/src/connectors/{ConnectorCard,ConnectorsPage}.tsx`
- `openspec/specs/{chat-ui,saved-conversations,app-shell}/spec.md` (via the deltas)
