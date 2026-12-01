## Task
1.1 Failing DOM test first in `documents.dom.test.tsx`: with four PDFs, one in "HR Policies", GIVEN a collection selected THEN All, PDF and Word count only its documents ("All 1", "PDF 1", "Word 0"); GIVEN Unsorted THEN only documents in no collection; GIVEN All documents THEN every document; GIVEN a search query THEN the counts do not change.
1.2 Compute the type counts in `DocumentsPage.tsx` from `filterBySelection(documents, selected)`, so 1.1 passes; run `npm test`, lint and build.

(Run together as requested, in one sonnet 5.5 sub agent: 1.1 first, confirm it fails, then 1.2.)

## Scope
- Guide read: `docs/guides/frontend-development-guide.md`.
- Add one DOM test beside the existing type-filter test, reusing `stubApi`/`doc`.
- In `DocumentsPage.tsx`, compute `const inSelection = filterBySelection(documents, selected)` once and derive each count from it.

## Not in scope
- Search query affecting counts (must stay unaffected); API, data, retrieval changes; `pageLogic.ts`.

## Files
| File | Change |
| --- | --- |
| `frontend/src/documents/documents.dom.test.tsx` | New test: 4 PDFs, one in HR Policies; click HR -> "All 1/PDF 1/Word 0"; Unsorted -> "All 3/PDF 3/Word 0"; All documents -> "All 4/PDF 4/Word 0"; type a query -> counts unchanged |
| `frontend/src/documents/DocumentsPage.tsx` | Counts from `filterBySelection(documents, selected)` (line ~148) |

## Tests
- The new test fails before 1.2 (counts show 4) and passes after.

## Checks to run
- `cd frontend && npm test && npm run lint && npm run build`

## Risks / Questions
- none
