## Task
2.2 GIVEN the Documents page WHEN a file is uploaded or a document is deleted THEN the list and the sidebar count update (API stubbed).

## Scope
- Guide read: `docs/guides/frontend-development-guide.md` §7.1. The test needs effects, file and click events, and a confirm dialog, so it opts into jsdom.
- One new file, `frontend/src/documents/documents.dom.test.tsx`, with the `// @vitest-environment jsdom` docblock and two tests.
- It renders the real `<App />` at `/app/documents` (`window.history.replaceState` before render). `fetch` is stubbed with a stateful in-file document array:
  - `GET /documents` returns the array.
  - `POST /documents` returns 201 `{ title, chunks }` and prepends a synthetic document.
  - `DELETE /documents/{id}` returns 204 and removes it.
  - `GET /conversations`, `/unanswered` and `/quality` return the same stubs as 2.1.
  - An unknown request throws.
- Upload test:
  1. Start with one document, "Sample Policy". The sidebar link reads "Documents (1)".
  2. Upload a synthetic `File` through the "Upload a PDF or Word document" input with `user.upload`.
  3. Wait for the new title in the list and the "Documents (2)" link.
- Delete test:
  1. Start with two documents.
  2. Click `Delete <title>`, confirm in the dialog.
  3. The title leaves the list and the link reads "Documents (1)".
- `ResizeObserver` is stubbed in the file only if the Documents page mounts the chat thread (it does: the chat stays mounted but hidden), so yes.

## Not in scope
- The drawer test (2.3) and the guide rewrite (3.1).
- Search and type filters, upload failure messages, the first-run empty state, and the samples button.
- A shared stub or helper module. 2.1 and 2.2 each keep their stub inline, which is two copies. A shared helper waits until 2.3 shows the third need.
- Any change to production code.

## Files
| File | Change |
| --- | --- |
| `frontend/src/documents/documents.dom.test.tsx` | new DOM acceptance tests |

## Tests
- "Upload adds the document to the list and the sidebar count" (task 2.2, upload half).
- "Delete removes the document from the list and the sidebar count" (task 2.2, delete half).
- Each is proved to fail by temporarily breaking the step it checks (skip the upload or the confirm click), as in 2.1.

## Checks to run
- `cd frontend && npx vitest run src/documents/documents.dom.test.tsx`
- `cd frontend && npm test`
- `cd frontend && npm run lint`
- `cd frontend && npm run build`

## Risks / Questions
- The sidebar shows "Documents (N)" in the desktop sidebar. The drawer's copy isn't rendered while it is closed (UNVERIFIED), so I expect a single match. I use `getAllByRole` and take the first if there are several.
- The confirm dialog renders in a portal. Testing Library queries `document.body`, so `screen` should find it (UNVERIFIED).
- jsdom's `File` upload with `accept=".pdf,.docx"` filters by file type in `user-event`. I give the synthetic file a `.pdf` name and `application/pdf` type to be accepted.
- Synthetic data only: fake titles, fake file bytes.
