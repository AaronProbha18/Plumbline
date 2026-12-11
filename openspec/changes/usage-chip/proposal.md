Issue: #116

Depends on #112 (the chat adapter's `.usage`). Implementation starts after #204 merges; `main` is merged in once then.

## Why

People asking questions can't see what an answer used: tokens, time, or how many model calls. Only maintainers see token numbers, and only in eval reports (#113).

## What Changes

- The answering graph records each model call it makes: usage (prompt and completion tokens, as the adapter reports them), time in ms, the number of chunks sent, and a reason code from the existing verdict (`answered`, `not_in_sources`, `retry_no_citation`, `retry_no_text`, or `abstained` after a retry). Prompts, parameters and the retry decision are unchanged, and a test proves the requests are byte-identical to `main`'s.
- The chat service adds the model id to each call. Cost is not recorded: after #112 every model is local (Ollama only), so the chip shows "local, no cost" as plain text.
- `answers.usage jsonb`, nullable (Alembic revision plus `datamodel/models/plumbline`): the list of calls; null = saved before this change, `[]` = no model call.
- The `done` stream event carries `usage`; the saved-conversation turn carries it too.
- Chat UI: a muted usage chip under the citations (`▸ 812 tokens · 9.4 s`, `· 2 calls` when more than one), a button that expands an inline panel (model and "local, no cost", prompt tokens and sources, answer tokens, time, one row per call when more than one). Collapsed by default; the last open or closed choice is remembered in the browser. "no model call" for a refusal before generation, not expandable. No chip for answers saved before this change.
- Docs: the chat page in the user docs, and the stream contract in the backend guide.

## Non-Goals

- Hosted-model pricing and any cost field: the "est." cost, "cost unknown", custom base URLs, `PLUMBLINE_MODEL_LOCAL` and the private-address check. After #112 the app runs Ollama only; hosted pricing comes with hosted-provider support, as its own change.
- Recording cost. Hosted-provider support adds a cost field to the stored usage and uses #113's `token_prices`, the same function as the eval, so the chat and the eval can't price a model differently.
- Conversation or overall totals, budgets, limits; usage near the input box.
- Multi-model rows for routing; the per-call rows leave room for them.

## Capabilities

### New

- `chat-usage`: per-answer usage recorded, streamed, saved and shown.

### Modified

- none (the stream and restore payloads gain an optional field; existing requirements hold)

## Risk

| Area | Yes/No | Note |
| --- | --- | --- |
| Answer quality (retrieval, ranking, chunking, embeddings, prompts, graph) | No | The graph's generate step records each call; the requests it sends are unchanged, pinned by a byte-identity test against `main`'s requests. |
| Connector / ingestion | No | |
| Auth / document ACLs | No | |
| Public API or stream contract | Yes | `done` gains `usage`; the conversation turn gains `usage`. Additive. |
| Persistence / migration | Yes | `answers.usage jsonb` nullable; no backfill. |
| New external dependency or service | No | |

## Impact

`answering/graph.py`, `features/chat/service.py`, `features/feedback/repo.py` (answer insert), `features/conversations` (restore), a new Alembic revision, `datamodel/models/plumbline/domains/rag/tables/answers.yaml`; frontend `chat/adapter.ts`, `chat/restore.ts`, a new usage chip next to `Citations.tsx`, reusing the `shell/collapsed.ts` storage pattern; `docs/use/` chat page and `docs/guides/backend-development-guide.md`.
