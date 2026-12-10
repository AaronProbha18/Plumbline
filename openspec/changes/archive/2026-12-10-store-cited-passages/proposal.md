Issue: #218

## Why

A restored chat shows citations as title and locator only, because saving an answer drops the passage text, so cards can't expand (#211). The spike recommended storing the passage with the saved answer, and deleting a document clearing that text again.

## What Changes

- Saving an answer keeps each citation's `id` and `text` in `answers.citations`, next to the keys kept today.
- `GET /conversations/{id}` returns `id` and `text` on each turn citation when they were saved. For answers saved before this change both are `null`.
- A restored citation with text expands like a live one. One without text stays title and locator.
- Deleting a document clears `text` from every saved citation of that document, in the same transaction as the delete. The card then shows title, locator and "Source no longer indexed".
- The data-model entry for `answers.citations` and the privacy and your-data pages describe the new contents.

## Non-Goals

- Clearing passages on re-ingest (the document still exists).
- Re-fetching passages from the index.
- A schema migration (`citations` is already `jsonb`).
- Telling a deleted source apart from an unindexed one in the UI.
- Backfilling text into answers saved before this change.

## Capabilities

### New

- none

### Modified

- `saved-conversations`: restored citations carry and expand their passage.
- `document-management`: deleting a document clears its passages from saved answers.

## Risk

| Area | Yes/No | Note |
| --- | --- | --- |
| Answer quality (retrieval, ranking, chunking, embeddings, prompts, graph) | No | Only what is stored after the answer exists; retrieval and prompts unchanged. |
| Connector / ingestion | No | Re-ingest is out of scope. |
| Auth / document ACLs | No | Single-user install; no ACLs. |
| Public API or stream contract | Yes | `TurnCitation` gains optional `id` and `text`; additive. |
| Persistence / migration | Yes | Stored `answers.citations` contents change; no migration. |
| New external dependency or service | No | |

## Impact

- Backend: `features/feedback/service.py` (copied keys), `features/conversations/{schemas,service}.py`, `features/documents/{repo,service}.py`.
- Frontend: `chat/Citations.tsx`, `chat/adapter.ts` (type comment).
- Data model: `datamodel/models/plumbline/domains/rag/tables/answers.yaml`.
- Docs: `docs/run/privacy.md`, `docs/run/your-data.md`.
