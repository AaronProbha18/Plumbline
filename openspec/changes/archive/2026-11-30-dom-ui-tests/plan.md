## Task
3.1 Rewrite `docs/guides/frontend-development-guide.md` §7.1: Node static markup by default, jsdom + Testing Library per file only for effects, events and focus.

## Scope
- Guide read: the guide itself. Edit §7.1 only: retitle, and add a short paragraph and three bullets after the static-markup material.
- State only what the three DOM tests and the smoke test did: `// @vitest-environment jsdom`, `*.dom.test.tsx`, ResizeObserver stub, per-file fetch stub that throws on unknown URLs, `afterEach` cleanup.

## Not in scope
- Any code change. Rewriting the manual-check list, 7.2 to 7.4.

## Files
| File | Change |
| --- | --- |
| `docs/guides/frontend-development-guide.md` | §7.1 rewrite |

## Tests
- None (docs). Re-read the section for accuracy against the test files.

## Checks to run
- `cd frontend && npm test` (no code touched; sanity only)

## Risks / Questions
- The "jsdom ignores Tailwind classes" line comes from the task brief, not from a test assertion; it matches how drawer-focus.dom.test.tsx avoids CSS checks.
