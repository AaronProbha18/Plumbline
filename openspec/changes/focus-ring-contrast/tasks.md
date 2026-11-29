## 1. Test first

- [x] 1.1 In `design-tokens.test.ts`, add a test that `--ring` has at least 3:1 contrast against `--background` in light and dark, and a test that no file under `src/` uses a translucent ring (`ring/<n>`). Both fail on the current code.

## 2. Fix

- [ ] 2.1 Set `--ring` in both theme blocks of `index.css` so the contrast test passes.
- [ ] 2.2 Replace `outline-ring/50` and `ring-ring/50` with solid `outline-ring` and `ring-ring` everywhere in `src/` (including the vendored kit), so GIVEN any focusable control WHEN it has keyboard focus in light or dark mode THEN its indicator is at least 3:1 against the background. Run `npm test`, lint and build.
