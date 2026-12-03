## Context

On `main` after #97: `features/chat/routes.py` imports `build_graph` from `plumbline.graph` under the route entry `("plumbline.graph", "#98")`. It checks `recorder.resolve` and raises `HTTPException(404, "Conversation not found")`; resolves the scope through `get_scoper`; returns `scope_empty`/`done` when the scope has no documents; runs the graph to completion (design D8, option A); rewrites a scoped refusal to "I can't answer that from <names>."; records through `get_recorder`'s `Recorder`; on any `Exception` logs "answer generation failed" and streams `error`; otherwise streams `abstain` or `delta`s plus `citations` without `filename`; ends with `done` unless it streamed `error`. `features/conversations/service.record_turn` records an answer with no conversation when `resolve` returns None, with a `ponytail:` note to raise `NotFound` when #98 moves the check.

## Decisions

### No `repo.py` (triage decision 1)

- `routes.py`, `service.py`, `schemas.py`. The #97 rule "a feature without `repo.py` imports no `psycopg` in its service" now covers chat. Fourth criterion: "the service's rules run without Postgres".

### Service returns the event list (triage decision 2)

- **Choice**: `service.answer(...) -> list[tuple[str, dict]]` returns today's events in order, including the `\S+\s*` delta split. The route: `events = service.answer(...)`, then `StreamingResponse(iter(_sse(e, d) for e, d in events), media_type="text/event-stream")`.
- **Why**: ADR 0005 names the `/chat` events as the feature's contract; the route stays one call; service tests assert the exact stream.
- **Future constraint (recorded in ADR 0005)**: if chat ever streams tokens as they are generated (a generator, not a list), the `NotFound` check must still run before the first event is produced, or an unknown conversation becomes a 200 with a broken stream.

### Unknown conversation in chat (triage decision 3)

- `if request.conversation_id and not recorder.resolve(request.conversation_id): raise NotFound("Conversation not found")`, before the scoper, graph or recorder run. Raised before `StreamingResponse` exists, so it is still a 404 with `{"detail": "Conversation not found"}`.

### `record_turn` raises `NotFound` (triage decision 4, deliberate behaviour change)

- **Choice**: inside `record_turn`'s transaction, when a `conversation_id` is given and `repo.resolve` returns None, raise `NotFound("Conversation not found")` before `record_answer`. The transaction exits with the exception, so nothing is stored. The `ponytail:` note is removed.
- **Effect**: `/chat` is unchanged (decision 3 checks first). A conversation deleted between that check and the write now reaches decision 5's catch-all: the `error` event only (as today), nothing stored. Before, the answer was stored with `conversation_id` NULL.
- **Test**: `test_record_turn_unknown_conversation_id_is_recorded_without_one` becomes `test_record_turn_unknown_conversation_id_raises_and_records_nothing`: `pytest.raises(NotFound, match="^Conversation not found$")`, `record_answer` not called, `touch` not called. Mapped in `verification.md`.
- **PR body**: a "Behaviour change" section describing the deleted-mid-request case.

### Catch-all (triage decision 5)

- `except Exception` (not `BaseException`) around the graph call, the scoped-refusal rewrite and `recorder(...)`; `log.exception("answer generation failed")`; the one event `error` (`{"message": "answer generation failed"}`), no `done`, as today. Not `Unavailable`: it is a 200 stream event, not an HTTP error.

### Graph access (triage decision 6)

- `from plumbline.graph import build_graph` in `service.py` under `LEGACY_SERVICE_IMPORTS` `"features/chat/service.py": {("plumbline.graph", "#99")}`; tests replace it with `monkeypatch.setattr(service, "build_graph", ...)`.

### Dependencies stay in the route (triage decision 7)

- The route keeps `get_retriever`, `get_llm`, `get_recorder`, `get_scoper` and `Cfg`; it passes `search=retriever`, `llm`, `recorder`, `scoper` and `threshold=settings.abstain_threshold`. The scoped search (`lambda q, k: retriever(q, k, scope["pks"])`) is built in the service. `test_chat_api.py`'s `dependency_overrides` and assertions are unchanged.

### Unit tests (triage decision 8)

- `tests/test_chat_service.py`, fake graph, recorder and scoper, no Postgres:
  - unknown conversation raises `NotFound` and the graph is not called;
  - empty scope gives `scope_empty` then `done` with `answer_id` None and the request's `conversation_id`;
  - a scoped refusal becomes "I can't answer that from A, B.";
  - the graph raises: only the `error` event (no `done`, as today);
  - the recorder raises: same;
  - the recorder raises `NotFound` after the graph ran (conversation deleted mid-request): only the `error` event;
  - citations lose `filename`; deltas split on `\S+\s*`;
  - a scoped search passes `pks` to the retriever.

### Boundaries (triage decision 9)

- Remove `"features/chat/routes.py": {("plumbline.graph", "#98")}`; add the chat service entry; add `chat` to `FEATURE_PACKAGES`. Each failure shown once.

## Interfaces

```python
# features/chat/service.py
def answer(request: ChatRequest, *, search, llm, recorder, scoper,
           threshold: float) -> list[tuple[str, dict]]: ...   # NotFound
```

## Data

none

## Risks / Open Questions

- `build_graph` is imported from the flat `graph.py` until #99.
