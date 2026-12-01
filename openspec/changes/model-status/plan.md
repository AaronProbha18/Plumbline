## Task
2.2 Sidebar Model card shows Checking / Active / Unavailable (reason in title + aria-label).

## Plan
- Sidebar.tsx: modelStatus prop, status words + colours, drop "Configured"; thread through AppShell, SidebarDrawer, App (useModelStatus).
- Tests in Sidebar.test.tsx; design-tokens pair --destructive/--card.
## Checks
npm run lint, build, test
