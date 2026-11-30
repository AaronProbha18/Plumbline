Issue: #61

## Why

After a document is added there is no way to tell which unanswered questions it fixed, and removing rows on upload would hide real gaps. Re-asking through `POST /chat` would record a new answer and conversation turn, counting as a new ask.

## What Changes

- `unanswered_questions` gains `resolved_at`, `resolved_document_id` (FK to `documents`, `ON DELETE SET NULL`), `resolved_document_title` (copied) and `last_rechecked_at` (migration `0005`, mirrored in `datamodel/models/plumbline`).
- `POST /unanswered/{id}/recheck` runs the question through `build_graph` (the chat pipeline) without recording an answer, conversation or turn. A cited answer marks the question resolved with the first citation's document and the time; a refusal stamps `last_rechecked_at`. Returns `{resolved: bool, document_title?: str}`; 404 for an unknown id, 503 when the model is unavailable (nothing written).
- `GET /unanswered` hides resolved questions unless they have an unanswered event newer than `resolved_at`, and adds `may_be_answered`: true when the newest document's `created_at` is later than both the group's last event and `last_rechecked_at`.
- Unanswered page: "May be answered now" on marked open rows, a Re-check action per row, and Re-check all, which re-checks rows one at a time from the client with announced progress; a failed row shows an error and the run continues; leaving the page stops the run.
- Docs: architecture overview (table columns, recheck route) and the frontend or backend guide note that a re-check holds the local model, so chat waits behind it.

## Non-Goals

- Automatic re-checking after uploads.
- Changing how answers are produced.
- Re-checking dismissed questions.
- A server-side job queue.

## Capabilities

### New

- none

### Modified

- `unanswered-questions`: resolution state, the re-check route and actions, and the "May be answered now" mark.

## Risk

| Area | Yes/No | Note |
| --- | --- | --- |
| Answer quality (retrieval, ranking, chunking, embeddings, prompts, graph) | No | Calls `build_graph` unchanged and reads its result; nothing that produces an answer changes. |
| Connector / ingestion | No | Reads `documents.created_at` only. |
| Auth / document ACLs | No | No user accounts yet. |
| Public API or stream contract | Yes | New `POST /unanswered/{id}/recheck`; `GET /unanswered` gains `may_be_answered` and hides resolved groups. |
| Persistence / migration | Yes | Four columns on `unanswered_questions`. |
| New external dependency or service | No | |

## Impact

`backend/migrations/versions/0005_*`, `datamodel/models/plumbline/domains/rag/tables/unanswered_questions.yaml`, `backend/src/plumbline/unanswered.py`, `backend/src/plumbline/api/app.py`, backend tests; `frontend/src/unanswered/*`; `docs/architecture/overview.md`, a guide note.
