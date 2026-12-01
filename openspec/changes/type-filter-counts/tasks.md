## 1. Fix

- [ ] 1.1 Failing DOM test first in `documents.dom.test.tsx`: with four PDFs, one in "HR Policies", GIVEN a collection selected THEN All, PDF and Word count only its documents ("All 1", "PDF 1", "Word 0"); GIVEN Unsorted THEN only documents in no collection; GIVEN All documents THEN every document; GIVEN a search query THEN the counts do not change.
- [ ] 1.2 Compute the type counts in `DocumentsPage.tsx` from `filterBySelection(documents, selected)`, so 1.1 passes; run `npm test`, lint and build.
