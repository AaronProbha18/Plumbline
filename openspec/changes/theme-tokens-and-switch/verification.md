# Verification: theme-tokens-and-switch

## Task 1.1: failing contrast checks before tokens

`npm test -- design-tokens` in `frontend/`, run on today's tokens (shadcn neutrals, `prefers-color-scheme` dark block). `destructive/10` (light) and `destructive/20` (dark) are composited over `--background` in linear light as the muted value. 4 of 12 tests fail, the other 8 pass:

```text
 ❯ src/design-tokens.test.ts (12 tests | 4 failed)
     × meets WCAG AA (4.5:1) for every text/background pair in light mode
     × meets WCAG AA (4.5:1) for every text/background pair in dark mode
     × meets 3:1 for every non-text part (field edge, focus ring) in light mode
     × meets 3:1 for every non-text part (field edge, focus ring) in dark mode

light AA:      --destructive on --destructive-muted: expected 4.388249731289183 to be greater than or equal to 4.5
dark AA:       --destructive on --destructive-muted: expected 3.155590310909468 to be greater than or equal to 4.5
light non-text: "--input on --background: 1.26", "--input on --card: 1.26"
dark non-text:  "--input on --background: missing", "--input on --card: missing"
```

The three measured failures reproduce: field edge on page 1.26:1 (light), destructive text on `destructive/10` 4.39:1 (light), destructive text on `destructive/20` 3.16:1 (dark). Dark `--input` is `oklch(1 0 0 / 15%)`, which the parser skips, so it reads "missing" rather than a ratio. `--ring` on `--background` passes 3:1 in both schemes.
