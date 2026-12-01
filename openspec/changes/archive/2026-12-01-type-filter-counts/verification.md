## Checks Run

Run from `D:\PROJECTS\Plumbline\frontend` in PowerShell (upper-case drive path, per AGENTS.md).

- `npm run lint` -> exit 0, clean.
- `npm test` -> exit 0, all files and tests pass, including the new "the type counts follow the selected collection and ignore the search query".
- `npm run build` -> exit 0; only the existing chunk-size warning.
- `openspec validate type-filter-counts` -> "Change 'type-filter-counts' is valid".
- Red before green: the new test failed before the fix (`expected [ 'All 4', 'PDF 4', 'Word 0' ] to deeply equal [ 'All 1', 'PDF 1', 'Word 0' ]`; sub agent run, test commit `a2c51d1`, fix commit `cd9ea04`).
- Not run: backend checks (no backend change), eval (not an answer-quality change), drift check (no `db-change`).

## Confirms

The type counts now come from `filterBySelection(documents, selected)`. The test covers a selected collection, Unsorted, All documents, and a search query leaving the counts unchanged.

## Deviation

none

## Verdict

PASS
