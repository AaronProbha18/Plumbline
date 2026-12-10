Issue: #209

Lands before #209's siblings B and D. #187 (embedding mismatch toast) is merged; #207 (PR #214) has no code overlap yet.

## Why

The tokens are shadcn neutrals with dark mode only from the OS, there is no theme switch, and the spike measured three failures: field edge on page 1.26:1 (light), destructive text on `destructive/10` 3.99:1 (light). The spike also reported destructive text on `destructive/20` at 3.16:1 (dark), but it blended in linear light. A browser blends in gamma-encoded sRGB, which gives 5.30:1 (dark, passes) and 3.99:1 rather than 4.39:1 (light).

## What Changes

- `design-tokens.test.ts` first: a 3:1 non-text group (field edge on page and on surface, accent focus ring on page) and the danger text pairs, shown failing on today's tokens before any token changes. The parser also reads hex values and the `[data-theme="dark"]` block, not only `:root` and the `prefers-color-scheme` block.
- `index.css` tokens take the "Theme" board palette as hex values, as given. Existing names keep their roles, mapped as page `--background`, surface `--card`/`--popover`, subtle `--muted`/`--secondary`/`--accent`, text `--foreground`, secondary text `--muted-foreground`, divider `--border`, field edge `--input`, primary/on-primary `--primary`/`--primary-foreground`, accent `--ring`, warning `--warning-muted`/`--warning-border`/`--warning`, danger `--destructive`, success `--success`. New: `--sidebar`, `--brand`, `--brand-muted`, `--brand-foreground` (accent, soft, text; shadcn's `--accent` is the hover surface), `--destructive-muted`, `--destructive-solid`.
- Dark tokens move from `@media (prefers-color-scheme: dark)` to `:root[data-theme="dark"]`, plus `@custom-variant dark` so the six existing `dark:` uses follow it. An inline script in `index.html` sets `data-theme` to `light` or `dark` before first paint, resolving the OS scheme through `matchMedia` while no theme is stored, and following OS changes until a theme is stored or chosen.
- A light/dark switch (`role="switch"`, named "Dark theme", a 60x34 pill with a sun and a moon) at the right of every page header: right of the scope switcher in a chat, right of the page action elsewhere. With no stored theme the theme follows the OS and keeps following it. A toggle to the OS's own scheme removes `plumbline.theme` from `localStorage`; a toggle to the other scheme stores `light` or `dark`. A tooltip describes the action. The title shares its row with the switch, so a narrow width wraps the scope switcher or action, not the switch. The scope switcher's own narrow-width collapse is #222.
- Type scale 30/24/18/15/14/13/12 as theme tokens. The `text-[11px]`/`[13px]`/`[15px]`/`[22px]`/`[28px]` one-offs are replaced.
- The #187 mismatch toast and the Sidebar's mismatch marker already use the `warning*` tokens, so they pick up the new values with no code change. Their pairs are re-measured in both themes.
- ADR 0006 records the switch, replacing guide section 6's "dark mode follows the OS". Guide section 6 is updated.
- app-shell spec: ADDED requirement for the theme switch.

## Confirmed Low-Risk

Frontend styling, one header control and docs. No retrieval, prompt, connector, ingestion, API or database change. Answer quality: No.

## Impact

- `frontend/src/index.css`, `frontend/index.html`, `frontend/src/design-tokens.test.ts`
- `frontend/src/shell/ThemeToggle.tsx` and `theme.ts` (storage pattern from `collapsed.ts`), `chat/ChatHeader.tsx`, `shell/PageHeader.tsx`, tests
- Files with size one-offs: `chat/EmbeddingMismatchToast.tsx`, `chat/FirstRun.tsx`, `collections/CollectionsPanel.tsx`, `collections/RowMenu.tsx`, `components/assistant-ui/elements/{markdown-text,thread.aui}.tsx`, `shell/PageHeader.tsx`, `shell/Sidebar.tsx`, `unanswered/UnansweredPage.tsx`
- `docs/adr/0006-theme-switch.md`, `docs/guides/frontend-development-guide.md` section 6
- `openspec/specs/app-shell/spec.md` (via the delta)
