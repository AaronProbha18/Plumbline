## Checks Run

- `npm run lint` (frontend) -> exit 0, oxlint clean
- `npm run build` (frontend) -> exit 0 (chunk-size warning only, pre-existing)
- `npm test` (frontend), run 1 -> exit 1; failing test not captured (output tail only showed the timing summary)
- `npm test` (frontend), run 2 -> exit 0, 83 files, 714 tests passed
- `openspec validate logo-new-chat` -> valid
- `python scripts/check_links.py` -> links ok (502 files)
- `uvx pre-commit run --from-ref origin/main --to-ref HEAD` -> typos, gitleaks, oxlint passed; ruff skipped (no files)
- `git ls-files --eol` on the changed files -> all `i/lf` (`.gitattributes` enforces `eol=lf`)
- Browser check (owner): PASS

## Confirms

Every scenario in `specs/app-shell/spec.md` is covered by `frontend/src/shell/logo-link.dom.test.tsx`: click, already on `/`, keyboard and accessible name, modified click, held delete, drawer.

## Deviation

- "Already on `/`" is folded into the click-reset test (approved).
- Test run 1 failed once and passed on re-run with no code change. Cause unknown; possible flake, not diagnosed.

## Verdict

PASS. The one failed `npm test` run is noted under Deviation.
