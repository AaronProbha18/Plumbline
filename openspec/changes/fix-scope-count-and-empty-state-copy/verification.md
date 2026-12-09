## Checks Run

Run in this session from `D:\PROJECTS\plumbline-207` at HEAD `3990a66`.

- `openspec validate fix-scope-count-and-empty-state-copy` -> valid.
- `npm run lint` (frontend) -> exit 0, no warnings. Two `no-unsafe-optional-chaining` warnings in the `stubApi` 415 branch of `documents.dom.test.tsx` were cleared in `3c64b2d`.
- `npm run build` (frontend, `tsc -b && vite build`) -> built.
- `npm test` (frontend) -> 63 files, 523 tests passed.
- `uvx pre-commit run --from-ref origin/main --to-ref HEAD` -> all applicable hooks passed (oxlint, typos, secrets, whitespace, line endings); Python hooks skipped, no Python files.
- Docs grep: `grep -rn` for the old and new strings in `docs/` and `README.md` -> no matches, so no user-doc update is needed.
- No `db-change` or `answer-quality-change` label: no drift check, no eval.

Test evidence run by the implementing agent (reported, not re-run by me):

- The two 5.1 DOM tests (`-t "unsupported upload"`) were run against the pre-5.1 `DocumentsPage.tsx` and `upload/api.ts` from `290129a`: 2 failed, 8 skipped.
  - "shows the file name and the connector types inline": `expected "vi.fn()" to be called with arguments: [ '/connectors' ]`.
  - "falls back to PDF and Word (.docx) while the connector list is not loaded": `Unable to find an element with the text: notes.txt wasn't added. Plumbline reads PDF and Word (.docx) files.`
  - Files restored with `git checkout`; `documents.dom.test.tsx` then passed 10 of 10.

## Confirms

- 1.1: the scope menu total comes from `documentCount` (4 documents, 3 in collections, menu shows 4).
- 2.1: the chat welcome always shows the citation sentence; the upload hint and the `hasDocuments` prop on `Thread` were removed. With zero documents and a clean load, FirstRun replaces the chat. When the document list fails to load, the count is unknown and the welcome reads like "has documents"; `AppShell.test.tsx` asserts it.
- 3.1, 3.2: an empty collection and a no-result search show separate messages; "Clear search" empties the search.
- 4.1: open = 0 with dismissed > 0 shows "No open questions · N dismissed"; the link and the "Dismissed N" tab read the same `counts.dismissed` (asserted).
- 2.1: the "no documents" upload hint is reachable only when the document list fails to load (`AppShell.tsx:68`, `:84-98`; a clean load with zero documents shows FirstRun). Covered by a test in `AppShell.test.tsx`.
- FirstRun (`chat/FirstRun.tsx`) now says "passage" to match the welcome text; decided with the owner, added to #207 and listed under "Also changed" in the PR.
- 5.1: an unsupported upload shows the file name and the connector extensions sorted alphabetically (".docx and .pdf"), with the "PDF and Word (.docx)" fallback; the backend detail is not shown. Tests feed unsorted input.
- Test rework: no old assertion was dropped without a replacement.
  - 3.1: the old "No documents match." check in "the panel buttons are reachable by keyboard" became the empty-collection message. "No documents match." now lives in two new tests (search with no results, search inside an empty collection).
  - 4.1: the old no-rows check with `open: 2, dismissed: 1` became `open: 0, dismissed: 0`. The `not.toContain` check is kept, and a `dismissed: 3` case plus a new link and tab test were added. The old assertion changed meaning on purpose.

## Deviation

- Type order: the issue said ".pdf and .docx". Decided with the owner: sort alphabetically in the frontend, so ".docx and .pdf". Issue #207 and `proposal.md` are updated; mention it in the PR.

Verdict: PASS.
