Issue: #72

Depends on: #71 (`document-collections`). Implementation starts after it merges; rebase this branch on `main` first.

## Why

Every question searches every document, so unrelated documents can crowd out the right passages, and there is no way to ask "only within HR Policies".

## What Changes

- `retrieval.retrieve` takes an optional set of collections and filters chunks to documents in them inside the SQL query, before ranking. No scope = today's query unchanged.
- `POST /chat` accepts optional `scope: [col_…]`. Unknown ids are dropped. If the scope resolves to no documents, the stream returns a `scope_empty` event and nothing is recorded.
- A scoped refusal says "I can't answer that from <names>." The abstention threshold is unchanged.
- Migration `0007`: `answers.scope` and `conversations.scope` (`jsonb`, null = All documents), each a copied list of `{id, name}`. Mirrored in `datamodel/models/plumbline`. Answers keep the scope as asked, so renames and deletes do not change history.
- The Unanswered list skips refusals recorded with a scope (triage decision a); thumbs-down on scoped answers still count.
- Chat header: a scope dropdown (All documents, or Selected collections with checkboxes); a scope chip in the composer; "Searched: <names>" under each scoped answer; "Search all documents instead" on a scoped refusal and on the empty-scope message, which re-asks the question as a new turn with All documents and leaves the chat's scope unchanged. Reopening a saved chat restores its scope.
- Docs: architecture overview (chat request, retrieval filter, new columns, Unanswered rule), the chat section of the frontend guide.

## Non-Goals

- Restricting access to collections.
- Choosing individual documents.
- Picking a collection from the question automatically.
- A scoped eval run (scoped correctness is covered by deterministic retrieval tests).

## Capabilities

### New

- `chat-scope`: scoping retrieval and the chat to collections.

### Modified

- none (the Unanswered rule is stated in `chat-scope`'s requirements to avoid conflicting deltas with in-flight changes)

## Risk

| Area | Yes/No | Note |
| --- | --- | --- |
| Answer quality (retrieval, ranking, chunking, embeddings, prompts, graph) | Yes | The retrieval query gains a filter; with All documents it must be unchanged. |
| Connector / ingestion | No | |
| Auth / document ACLs | No | Scope narrows search; it does not restrict access. |
| Public API or stream contract | Yes | `POST /chat` gains `scope`; new `scope_empty` stream event; conversation reads return `scope`. |
| Persistence / migration | Yes | `scope` columns on `answers` and `conversations`. |
| New external dependency or service | No | |

## Impact

`backend/src/plumbline/{retrieval,unanswered,conversations,feedback}.py`, `backend/src/plumbline/api/app.py`, `backend/migrations/versions/0007_*`, `datamodel/models/plumbline/domains/rag/tables/{answers,conversations}.yaml`, backend tests; `frontend/src/chat/*`; `docs/architecture/overview.md`, the frontend guide.
