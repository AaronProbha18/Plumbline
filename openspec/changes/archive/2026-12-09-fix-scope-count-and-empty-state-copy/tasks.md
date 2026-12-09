## 1. Scope total

- [x] 1.1 Add `totalDocuments` to `ScopeMenu`, pass `documentCount` from `ScopedChat`, delete the sum and its comment; test: 4 documents, 1 in a collection, menu shows 4

## 2. Welcome text

- [x] 2.1 The chat welcome always shows the citation sentence (the empty library is covered by the FirstRun screen); no upload hint, no `hasDocuments` prop on `Thread`; test

## 3. Documents empty states

- [x] 3.1 Empty collection with no search shows the "No documents in <collection> yet..." message; test
- [x] 3.2 Search with no results shows "No documents match." with a "Clear search" action that empties the search; test

## 4. Unanswered after dismissing

- [x] 4.1 open = 0 and dismissed > 0 shows "No open questions · N dismissed" with a link that opens the Dismissed tab; the long text stays when both are 0; test

## 5. Upload error

- [x] 5.1 Build "<file> wasn't added. Plumbline reads <types> files." from `useConnectors` extensions, fallback "PDF and Word (.docx)" until loaded; show it inline for kind `unsupported`, not the backend detail; tests for loaded and not-loaded
