## Task
1.1 In `design-tokens.test.ts`, add a test that `--ring` has at least 3:1 contrast against `--background` in light and dark, and a test that no file under `src/` uses a translucent ring (`ring/<n>`). Both fail on the current code.

## Scope
- Two tests in design-tokens.test.ts, reusing `tokens`, `contrast`, `tokenBlocks`. Guide read: frontend-development-guide.md (focus rule, §6).
- Translucent test scans `src/**` (non-test files) for `(outline-ring|ring-ring)/<n>` via node fs.
## Not in scope
- Fixing --ring or classes (2.1, 2.2); destructive ring tints.

## Files
| File | Change |
| --- | --- |
| frontend/src/design-tokens.test.ts | add 2 tests |

## Tests
- ring >= 3:1 on background, light and dark (fails: 0.708 on white ~2.6:1).
- no translucent ring token in src (fails: 8 hits).

## Checks to run
- npx vitest run src/design-tokens.test.ts (expect 2 failures)

## Risks / Questions
- none
