## Task
2.1 Set `--ring` in both theme blocks of `index.css` so the contrast test passes.

## Scope
- Light `--ring` darkened to oklch(0.6 0 0) (~3.9:1 on white). Dark `--ring` already passes (0.556 on 0.145), left unchanged. Guide: frontend-development-guide.md.
## Not in scope
- Class changes (2.2).

## Files
| File | Change |
| --- | --- |
| frontend/src/index.css | light --ring value |

## Tests
- design-tokens.test.ts ring contrast test passes.

## Checks to run
- npx vitest run src/design-tokens.test.ts (translucent test still fails until 2.2)

## Risks / Questions
- none
