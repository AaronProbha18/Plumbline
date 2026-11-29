## 1. DOM test setup

- [x] 1.1 Add `jsdom`, `@testing-library/react`, `@testing-library/user-event` as frontend dev dependencies; add one trivial `// @vitest-environment jsdom` smoke test proving `npm test` runs both Node and jsdom files.

## 2. Acceptance tests

- [x] 2.1 GIVEN a chat with an answer WHEN the person activates New chat THEN the thread is empty (fetch stubbed, no live backend).
- [x] 2.2 GIVEN the Documents page WHEN a file is uploaded or a document is deleted THEN the list and the sidebar count update (API stubbed).
- [x] 2.3 GIVEN the narrow-window drawer WHEN it opens and closes THEN focus moves in and returns to the menu button.

## 3. Guide

- [ ] 3.1 Rewrite `docs/guides/frontend-development-guide.md` §7.1: Node static markup by default, jsdom + Testing Library per file only for effects, events and focus.
