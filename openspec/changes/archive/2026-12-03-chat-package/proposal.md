Issue: #98

Follows ADR 0005 ("Anatomy of a feature package", set by #92; features without SQL, set by #97), migration step 5, the last feature. Builds on `main` after #97.

## Why

`features/chat/routes.py` holds the whole turn: the unknown-conversation 404, the empty-scope short-circuit, the scoped refusal text, the graph call, the catch-all error event, the citation filtering and the SSE formatting. None of it can be tested without the HTTP stack.

**Corrected premise.** The issue says chat "mixes HTTP, rules and raw SQL". Chat has no SQL: it records through the conversations service's `Recorder`, scopes through the collections service and retrieves through `api/deps`. So it has no `repo.py` (ADR 0005 rule from #97), and the fourth acceptance criterion ("unit-tested with a fake repo") is rewritten as **"the service's rules run without Postgres"**.

## What Changes

- `features/chat/service.py`: `answer(request, *, search, llm, recorder, scoper, threshold) -> list[tuple[str, dict]]`, the ordered `(event, data)` pairs of today's stream, delta split included. It raises `NotFound("Conversation not found")` through `recorder.resolve` before anything runs; returns `scope_empty`/`done` for an empty scope; rewrites a scoped refusal; catches `Exception` around the graph and the recorder, logs it, and returns the single event `error` (no `done`, as today); strips `filename` from citations. It imports `build_graph` from `plumbline.graph` under `LEGACY_SERVICE_IMPORTS` `("plumbline.graph", "#99")`.
- `features/chat/routes.py`: one call to the service, `_sse` formatting and `StreamingResponse`; keeps `get_retriever`, `get_llm`, `get_recorder`, `get_scoper` and passes their values.
- `features/chat/schemas.py`: `ChatRequest` unchanged. No `repo.py`.
- **Behaviour change (deliberate, from #93's `ponytail:` note):** `features/conversations/service.record_turn` raises `NotFound("Conversation not found")` for an unknown `conversation_id`, inside its transaction, before recording. Through `/chat` nothing changes, since chat checks first; a conversation deleted between that check and the write now yields the `error` event with nothing stored, instead of an answer stored with no conversation.
- `test_boundaries.py`: remove `("plumbline.graph", "#98")` from the chat routes; add the chat service entry; add `chat` to `FEATURE_PACKAGES`.
- Docs: ADR 0005's "Chat and conversations" paragraph says chat **calls** only `features.conversations.service`, drops the "until #98" sentences, and records that a future streaming (generator) response must still raise `NotFound` before the first event. Architecture overview and backend guide.

**Deviation from the first acceptance criterion:** `test_conversations_service.py::test_record_turn_unknown_conversation_id_is_recorded_without_one`, which pinned today's behaviour for this change to flip, becomes a test that `record_turn` raises `NotFound` and records nothing. `verification.md` maps it.

## Non-Goals

- Token-by-token streaming; changing the SSE events, URLs, statuses or stored rows on the `/chat` path; the graph's move to `answering/` (#99); response models (#109); other features.

## Capabilities

### New

- none

### Modified

- none (refactor plus one deliberate service-level change recorded above; archived with `--skip-specs`)

## Risk

| Area | Yes/No | Note |
| --- | --- | --- |
| Answer quality (retrieval, ranking, chunking, embeddings, prompts, graph) | No | Same graph, threshold, retriever and scoped search; answer text and events identical. |
| Connector / ingestion | No | |
| Auth / document ACLs | No | |
| Public API or stream contract | No | Event names, order and payloads, the 404 body and the OpenAPI fixture stay identical. |
| Persistence / migration | Yes (narrow) | `record_turn` no longer stores an answer for a conversation that disappeared mid-request; it stores nothing. No migration. |
| New external dependency or service | No | |

## Impact

`backend/src/plumbline/features/chat/{routes,service,schemas}.py`, `features/conversations/service.py` (`record_turn`); backend tests (`test_boundaries.py`, new `test_chat_service.py`, the one flipped conversations test); `docs/adr/0005-backend-feature-packages.md`, `docs/architecture/overview.md`, `docs/guides/backend-development-guide.md`.
