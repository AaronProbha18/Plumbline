## 1. Service

- [x] 1.1 `features/chat/service.py` `answer(...)` returning today's `(event, data)` list: `NotFound` before anything runs, empty scope, scoped refusal, catch-all `except Exception` with `log.exception`, citations without `filename`, delta split; `build_graph` from `plumbline.graph`. New `tests/test_chat_service.py` (fake graph, recorder and scoper; no Postgres) with every case in `design.md`, including the recorder raising `NotFound` after the graph ran.
- [x] 1.2 `features/conversations/service.record_turn` raises `NotFound("Conversation not found")` for an unknown `conversation_id` before `record_answer`, inside its transaction; remove the `ponytail:` note. Flip `test_record_turn_unknown_conversation_id_is_recorded_without_one` to `..._raises_and_records_nothing` (`record_answer` and `touch` not called).

## 2. Wiring

- [x] 2.1 `routes.py`: one call to `service.answer`, `_sse` formatting, `StreamingResponse`; same dependencies, values passed in; remove `("plumbline.graph", "#98")` from the chat routes in `test_boundaries.py` in the same commit, so the stale-entry check stays green. Full suite, `test_chat_api.py` (unchanged) and the OpenAPI fixture pass.
- [x] 2.2 `test_boundaries.py`: add `"features/chat/service.py": {("plumbline.graph", "#99")}`; add `chat` to `FEATURE_PACKAGES`. Show each failure once with a deliberate bad import, including `import psycopg` in `features/chat/service.py`.

## 3. Docs

- [x] 3.1 ADR 0005 "Chat and conversations": "Chat calls only `features.conversations.service`" (drop "once #98 removes its legacy entry"); drop "Chat's own check … stays in its route until #98 moves it"; add that a future generator-based stream must still raise `NotFound` before the first event. `docs/architecture/overview.md` "Ask: `POST /chat`" (steps 1 and 5) for the service and `record_turn`'s `NotFound`; `docs/guides/backend-development-guide.md` line 97 if the wording changes. Grep for other `features/chat/routes.py` references.
