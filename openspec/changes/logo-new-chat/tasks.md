## 1. Logo link

- [ ] 1.1 In the expanded sidebar, the logo and name become one `<a href="/">` ("Plumbline, new chat", image `alt=""`); a plain click calls `onNewChat()` and `onNavigate?.()`; a modified click goes to the browser; the collapse button stays separate with its tooltip; the collapsed sidebar is unchanged. Tests: click resets to an empty chat; already on `/` with a chat open still resets; keyboard tab stop and Enter; the accessible name; a modified click leaves the chat untouched; a held delete is sent; clicking never collapses the sidebar; the focus-ring and hover classes match the sidebar items' token classes (checked by class, not colour)
- [ ] 1.2 Drawer: tapping the logo in `SidebarDrawer` opens an empty new chat and closes the drawer. Test

## 2. Docs

- [ ] 2.1 `docs/use/saved-conversations.md` (next to New chat): "the logo also starts a new chat"; the frontend guide's `Sidebar.tsx` entry mentions the logo link. `scripts/check_links.py` passes
