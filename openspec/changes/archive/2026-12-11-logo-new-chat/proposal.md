Issue: #230

## Why

The logo and name at the top of the expanded sidebar are static, so the only way back to an empty chat is the New chat button.

## What Changes

- In the expanded sidebar, the logo and "Plumbline" become one `<a href="/">` named "Plumbline, new chat", with a decorative image (`alt=""`). A plain click calls `onNewChat()` and `onNavigate?.()`, as the New chat button does. A modified click (Ctrl, Cmd, Shift or middle button) goes to the browser. The pattern is `pageLink` and `isPlainClick` in `Sidebar.tsx`.
- Its focus ring and hover background use the same token classes as the sidebar items.
- The collapse button stays a separate control with its own tooltip. The collapsed sidebar doesn't change.
- The phone drawer renders the same sidebar, so the link is there too, and it closes the drawer.
- Held deletes (#212) are sent by `navigate`, which `startNewChat` calls, so the link sends them with no extra code. A test covers it.
- Docs: `docs/use/saved-conversations.md`, where New chat is described, gains "the logo also starts a new chat", and the frontend guide's `Sidebar.tsx` entry mentions the link.
- Spec delta: ADDED "Logo links to a new chat" in `app-shell`.

## Confirmed Low-Risk

One frontend component and two doc lines. No API, data, retrieval or auth change. Answer quality: No.

## Impact

- `frontend/src/shell/Sidebar.tsx` and its tests, `frontend/src/shell/SidebarDrawer` tests
- `docs/use/saved-conversations.md`, `docs/guides/frontend-development-guide.md`
- `openspec/specs/app-shell/spec.md` (via the delta)
