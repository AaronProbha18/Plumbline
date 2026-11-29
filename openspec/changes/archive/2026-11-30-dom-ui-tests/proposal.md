Issue: #47

## Why

New chat, the Documents list/sidebar count, and drawer focus need a DOM to test, so today they are only checked by hand.

## What Changes

- Add dev dependencies `jsdom`, `@testing-library/react`, `@testing-library/user-event` to `frontend/`.
- DOM tests opt in per file with `// @vitest-environment jsdom`; every existing test stays in Node with `renderToStaticMarkup`.
- New tests for the three acceptance criteria: New chat empties the thread; upload/delete updates the Documents list and sidebar count; the drawer moves focus in on open and back to the menu button on close.
- Rewrite frontend guide section 7.1: Node + static markup stays the default; jsdom + Testing Library only when a test needs effects, events or focus.

## Confirmed Low-Risk

Test code, dev dependencies and one guide section only; no retrieval, prompt, connector, ingestion, auth, API contract or DB change. The new dependencies need review in the PR.

## Impact

`frontend/package.json`, lockfile, new `*.dom.test.tsx` files near `src/chat/`, `src/documents/`, `src/shell/`; `docs/guides/frontend-development-guide.md` §7.1. Non-goal: end-to-end tests against a live backend or model.
