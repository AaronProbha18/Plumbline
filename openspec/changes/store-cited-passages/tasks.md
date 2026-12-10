## 1. Store passages

- [x] 1.1 `record_answer` copies `id` and `text` with each citation; test that a saved answer's `citations` holds both
- [x] 1.2 `TurnCitation` gains optional `id` and `text`, and restore returns them when saved; tests for a new answer and for one saved without them

## 2. Clear on delete

- [x] 2.1 Document delete clears `text` from that document's saved citations and deletes the document in one transaction; repo test on Postgres covers D's text cleared with title/locator and order kept, E's citation in the same answer untouched, and answers citing only other documents keep every passage

## 3. Frontend

- [x] 3.1 Minimal `Citations.tsx` change (#208 restyles it): a restored citation with `text` uses the same expandable form as a live one; update the `Citation` type comment; tests for restored-with-text, restored-without-text, and deleted source showing "Source no longer indexed"

## 4. Data model and docs

- [x] 4.1 Update the `answers.citations` description in `datamodel/models/plumbline/domains/rag/tables/answers.yaml`; `make validate test` in `datamodel/` passes
- [ ] 4.2 Update `docs/run/privacy.md` and `docs/run/your-data.md`: deleting a document also removes its quoted passages from saved answers
