Issue: #46

## Why

Focus rings measure about 2.6:1 against the background in light mode, below WCAG's 3:1 for non-text elements, and no test checks it.

## What Changes

- Darken light-mode `--ring` (and adjust dark-mode `--ring` if needed) in `frontend/src/index.css` so the solid ring is at least 3:1 against `--background` in both themes.
- Drop the 50% opacity on focus rings: `outline-ring/50` and `ring-ring/50` become `outline-ring` and `ring-ring` in the base layer, app components and the vendored kit, because a half-transparent ring falls below 3:1 whatever its token.
- `design-tokens.test.ts` measures `--ring` against `--background` in light and dark, and fails if any source file uses a translucent ring (`ring/<n>`).

## Confirmed Low-Risk

Visual token and class changes plus a test; no retrieval, prompt, connector, ingestion, auth, API or DB change. Non-goal: text contrast pairs, which already pass.

## Impact

`frontend/src/index.css`, `frontend/src/design-tokens.test.ts`, and the files using `ring/50` (`components/ui/*`, `components/assistant-ui/*`, `conversations/ChatList.tsx`, `feedback/FeedbackControls.tsx`, and others found by grep).
