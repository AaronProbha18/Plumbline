Issue: #207

## Why

Five UI messages are wrong or misleading: the scope menu total leaves out unsorted documents, the welcome text tells people with documents to upload one, two different empty Documents states share one message, Unanswered says "Nothing here yet" after questions were dismissed, and an unsupported upload shows the raw backend message.

## What changes

- `ScopeMenu` takes a `totalDocuments` prop fed from the same `documentCount` as the chat header; the sum over collections and its comment are deleted. A collection's own count is unchanged.
- The chat welcome text reads "Answers cite the passage they came from, or say the answer isn't in your documents." always. The upload hint is dropped: with no documents the FirstRun screen replaces the chat, so the hint was only reachable when the document list failed to load, where it would be wrong. `Thread` takes no `hasDocuments` prop.
- Documents shows "No documents in <collection> yet. Add them from All documents with the collection button." for an empty collection with no search, and a separate "No documents match." with a "Clear search" action for a search with no results.
- Unanswered shows "No open questions · N dismissed" with a link to the Dismissed tab when open = 0 and dismissed > 0.
- A failed unsupported upload shows "<file name> wasn't added. Plumbline reads <types> files." inline. The types come from the extensions in the existing `GET /connectors` list (`useConnectors`); until it loads, the fallback is "PDF and Word (.docx)". The backend detail is not shown. No toast (#212 moves it later).

The accepted types are joined as ".docx and .pdf" (sorted alphabetically) (e.g. "notes.txt wasn't added. Plumbline reads .docx and .pdf files."). The issue's "PDF and Word (.docx)" was only an example; it is kept as the not-yet-loaded fallback.

## Confirmed low-risk

Frontend copy and empty states only: no retrieval, prompt, connector, ingestion, auth, public contract or DB change. No spec quotes the old strings, so there is no spec delta (`skip_specs: true` in `.openspec.yaml`; archive with `--skip-specs`).

## Impact

- `frontend/src/chat/ScopeMenu.tsx`, `ScopedChat.tsx`
- `frontend/src/components/assistant-ui/elements/thread.aui.tsx`, `frontend/src/chat/ChatPane.tsx`
- `frontend/src/documents/DocumentsPage.tsx` (and `pageLogic.ts` if the message is built there), `frontend/src/upload/api.ts`
- `frontend/src/unanswered/UnansweredPage.tsx`
- Matching `*.test.tsx` files
