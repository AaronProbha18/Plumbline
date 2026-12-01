## 0. Prerequisite

- [x] 0.1 Confirm #71 is merged, rebase this branch on `main`, and check the design's table and column names against the merged code; update `design.md` if they differ.

## 1. Storage

- [x] 1.1 Alembic revision `0007` adds `scope jsonb` to `answers` and `conversations`; update `answers.yaml` and `conversations.yaml` in `datamodel/models/plumbline/domains/rag/tables/` in the same task (ADR 0004). Test upgrade and downgrade.

## 2. Retrieval

- [x] 2.1 `retrieve` takes optional `collection_ids` and filters in SQL before ranking; `None` keeps today's query. Tests over in-scope, out-of-scope and Unsorted documents: no out-of-scope passage is returned, and the unscoped result is unchanged.

## 3. Chat API

- [x] 3.1 `ChatRequest.scope`: resolve `col_` ids (drop unknown), pass them to the retriever, stream `scope_empty` and record nothing when the scope has no documents. Tests with a stub graph.
- [x] 3.2 Record the copied scope on `answers` and `conversations`; conversation reads return `scope`; a scoped refusal names the scope. Tests, including that renaming or deleting a collection leaves recorded scopes unchanged.
- [x] 3.3 The Unanswered query skips refusals with a scope (thumbs-down still count). Test.

## 4. Frontend

- [x] 4.1 Scope state in the chat: sent with each request, restored from a reopened conversation, `scope_empty` handled in `sse.ts` and the adapter. Tests.
- [x] 4.2 Scope dropdown in the chat header (All documents / Selected collections with checkboxes) and the composer chip. Tests, including keyboard open/close and announced choices.
- [x] 4.3 "Searched: <names>" under scoped answers, and "Search all documents instead" on scoped refusals and the empty-scope message, re-asking as a new turn with All documents. Tests that the chat's scope is unchanged afterwards.

## 5. Eval and docs

- [ ] 5.1 Run `uv run plumbline-eval` with All documents, compare against the latest baseline per `eval-plan.md`, commit the summary under `evals/baselines/scope-chat-collections/`, and record the results in `verification.md`.
- [ ] 5.2 `docs/architecture/overview.md` (chat request scope, retrieval filter, new columns, Unanswered rule) and the chat section of the frontend guide.
