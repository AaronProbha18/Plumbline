## Task
2.1 Routes call the service only (no `HTTPException`); `api/deps.get_recorder` builds the service's `Recorder` from `settings.llm` / `settings.embeddings`; remove `Recorder` and its `ponytail:` note from `deps.py`; delete `plumbline/conversations.py`; tests switch imports. Full suite and the OpenAPI fixture pass unchanged; API tests assert the 404 body text.

## Scope
Guides read: `docs/guides/backend-development-guide.md` (1.1 routes, 2.1 status codes, 3.1 errors, 8 testing), ADR 0005, `docs/architecture/overview.md` (module table, chat flow). Sources: `features/collections/routes.py` pattern, `api/errors.py`, the old module and its tests.

- `features/conversations/routes.py`: import `service` (`from plumbline.features.conversations import service`) instead of `plumbline.conversations`; no `HTTPException`; no `try`/`except`. Keep each function name, path, `status_code=204` and signature, so the OpenAPI fixture (operationIds derive from function names) is unchanged:
  - `list_conversations` -> `service.list_all(conn)`; `get_conversation` -> `service.get(conn, conversation_id)`; `rename_conversation` -> `service.rename(conn, conversation_id, request.title)`; `delete_conversation` -> `service.delete(...)` then `Response(status_code=204)`.
  - The service already raises `NotFound("Conversation not found")` and `InvalidTitle`; `api/errors.py` maps them to 404 and 422 with `{"detail": <message>}`, the same bodies as today. Routes only ever receive the service's public-id dicts, never a row or an internal id.
- `api/deps.py`: delete `class Recorder` and its `ponytail:` note; `get_recorder` becomes `return conversations_service.Recorder(conn, settings.llm or "", settings.embeddings or "")` (same `or ""` values as today); import `from plumbline.features.conversations import service as conversations_service` (the `collections_service` style already there); drop the now-unused `conversations` and `record_answer` imports. `psycopg`, `Settings`, `models` stay (still used).
- Delete `backend/src/plumbline/conversations.py` (no re-export). Its `InvalidTitle` goes with it; the service's `InvalidTitle` has the same bases `(InvalidInput, ValueError)`, so #89's error map still gives 422.
- `tests/test_boundaries.py`: remove only the one line `"features/conversations/routes.py": {("plumbline.conversations", "#93")}` from `LEGACY_ROUTE_IMPORTS`. This cannot wait for 2.2: the module no longer exists and the stale-entry test would fail the suite. Everything else in 2.2 (`LEGACY_SERVICE_IMPORTS`, `FEATURE_PACKAGES`, the deliberate bad-import demos) stays in 2.2.

**Every importer, from grep (all handled below):**

| Importer | Of | Handling |
| --- | --- | --- |
| `features/conversations/routes.py` | `plumbline.conversations` | switch to `service` |
| `api/deps.py` | `conversations` (`resolve`, `create`, `touch`) and `record_answer` | removed with `Recorder` |
| `tests/test_boundaries.py` line 84 | allowlist entry for the module | line removed |
| `tests/test_core_errors.py` | `from plumbline.conversations import InvalidTitle` | import `InvalidTitle` from `features.conversations.service`; same parametrised row `(InvalidTitle, InvalidInput)` |
| `tests/test_conversations.py` | the module and `deps.Recorder` | see Tests |
| `tests/test_conversations_api.py` | `deps.Recorder` | `_ask` uses `service.record_turn` (see Tests) |
| `tests/test_error_map.py` | `deps.Recorder` (line 96) | `service.record_turn` |
| `tests/test_chat_api.py` | `get_recorder` override and its own `FakeRecorder` | unchanged (no import of `Recorder`) |
| `features/chat/routes.py` | `get_recorder` | unchanged; still calls `recorder.resolve` and `recorder(question, result, threshold, conversation_id, scope)` |
| `AGENTS.md` line 32, `docs/architecture/overview.md` lines 40, 46, 118, `docs/guides/backend-development-guide.md` lines 132, 308-310 | prose naming `Recorder` in `api/deps.py` and `conversations.py` | not code; see Risks (docs are 3.1) |

## Not in scope
- `LEGACY_SERVICE_IMPORTS`, `FEATURE_PACKAGES` and per-file rules for conversations (2.2); docs and ADR (3.1); response models (#109); chat's 404 check (#98); `record_answer` (#95).
- Any change to SQL, URLs, status codes or bodies.

## Files
| File | Change |
| --- | --- |
| `backend/src/plumbline/features/conversations/routes.py` | call service only; no `HTTPException` |
| `backend/src/plumbline/api/deps.py` | remove `Recorder` + `ponytail:`; `get_recorder` builds the service `Recorder`; drop orphaned imports |
| `backend/src/plumbline/conversations.py` | delete |
| `backend/tests/test_boundaries.py` | remove the one `#93` routes allowlist line |
| `backend/tests/test_core_errors.py` | `InvalidTitle` import from the service |
| `backend/tests/test_error_map.py` | `Recorder(...)(...)` -> `service.record_turn(...)` |
| `backend/tests/test_conversations_api.py` | `_ask` -> `service.record_turn`; 404 body asserts (below) |
| `backend/tests/test_conversations.py` | delete; Postgres-backed record_turn tests move (below) |
| `backend/tests/test_conversations_record_turn.py` | new, `db` marker: 3 tests carried over from `test_conversations.py` |

## Tests
`_ask`/error-map call: `service.record_turn(db, question, result, threshold=0.3, chat_model="m", embedding_model="e", conversation_id=...)` returning `(answer_id, conversation_id)`, so no `Settings` in those tests.

Where each old `test_conversations.py` test goes (nothing is dropped silently):

| Old test | New home |
| --- | --- |
| title cut / whitespace (`create`) | `test_conversations_service.py::test_title_from_question...` (1.2) and `test_record_turn_new_conversation` (1.3) |
| `resolve` / `list_all` ordering / empty | `test_conversations_repo.py` (1.1) |
| `get` order, `indexed` true/false, deleted sources | mapping in `test_conversations_service.py::test_get_shapes...` (1.2); SQL in the repo test; end to end in `test_conversations_api.py` (citation `indexed` tests already there) |
| `rename` trims / rejects 1-200 / unknown | service tests (1.2) and API tests (422 body in `test_error_map.py::test_invalid_title_422`) |
| `delete` keeps answers and feedback | repo test (1.1) and `test_conversations_api.py::test_delete_keeps_the_rated_answer` |
| `test_recorder_creates_then_joins` | **kept on Postgres** in `test_conversations_record_turn.py`, using `service.Recorder(conn, "m", "e")`, `service.list_all`, `service.get` |
| `test_recorder_failure_leaves_no_conversation` | **kept on Postgres** there (real rollback: a result without `citations` raises `KeyError` inside `record_answer`; `service.list_all(conn) == []`). This is the only test proving the real transaction rolls back the inserted conversation; the 1.3 fake-connection test cannot |
| `test_scope_is_copied_...survives_rename_and_delete` | **kept on Postgres** there (`service.get` for reads, `service.rename`/`delete` where it used them) |

- Why a new small file rather than keeping `test_conversations.py`: the old file tested the deleted module; the three kept tests exercise `record_turn` through real SQL. `test_conversations_repo.py` stays the only Postgres test of the repo queries themselves.
- API tests assert the 404 body text `{"detail": "Conversation not found"}` for get (already), and add it to `test_rename_unknown_is_404`, and the delete of an unknown id (the second `delete` in `test_delete_then_gone`). `test_conversations_api.py` also gets one assertion that a response from list/get/rename has no `id` key and no integer ids (routes never see internal ids).
- OpenAPI fixture: `tests/test_openapi_contract.py` must pass with `tests/fixtures/openapi.json` unchanged.
- Chat: `tests/test_chat_api.py` unchanged (fake recorder through `get_recorder`). Add one test that `get_recorder(conn, settings)` returns a service `Recorder` with `chat_model`/`embedding_model` from `settings.llm`/`settings.embeddings` (and `""` when unset), without Postgres (dummy conn).

## Checks to run
Postgres up (`docker compose up -d db`) from the repo root, then from `backend/` (Windows: `python -m pytest`):
- `uv run ruff check . && uv run ruff format --check .`
- `uv run python -m pytest tests/test_conversations_record_turn.py tests/test_conversations_api.py tests/test_conversations_service.py tests/test_conversations_repo.py tests/test_error_map.py tests/test_core_errors.py tests/test_boundaries.py tests/test_openapi_contract.py tests/test_chat_api.py -q`
- `uv run python -m pytest -q` (full suite; the db tests must run, not skip)
- `grep -rn "plumbline.conversations\b\|deps import.*Recorder" backend` returns nothing (only `features.conversations`).

## Risks / Questions
- **Behaviour I cannot preserve exactly: none found.** Bodies and statuses are the same through the error map (`{"detail": str(exc)}`). Rename validates before the unknown-id check in both old and new, so an invalid title on an unknown id is still 422.
- **Postgres coverage that would be lost** if the old tests were simply deleted: real rollback (`test_recorder_failure_leaves_no_conversation`), create-then-join with `updated_at` bump, and scope copy/survival. Plan keeps all three in `test_conversations_record_turn.py`. Question: you said the repo test file should be the only Postgres file for these queries; this new file tests `record_turn` end to end, not the queries. Confirm it is acceptable, or say where else to put them (alternative: append them to `test_conversations_api.py`, which already has a `db` fixture).
- **`test_boundaries.py` line removal moves from 2.2 into 2.1** (the suite fails otherwise). 2.2's text still reads "drop the #93 routes allowlist entry"; I will leave `tasks.md` as is and say so in the report. Confirm, or suggest editing the 2.2 wording.
- **Docs go stale for one task.** `AGENTS.md` line 32, `overview.md` lines 40, 46, 118 and the backend guide lines 132, 308-310 name `Recorder` in `deps.py` and `conversations.py`. 3.1 covers the overview module table and ADR; the guide and AGENTS.md lines are not listed in 3.1. Options: (a) leave all docs to 3.1 and widen 3.1 to include these lines; (b) fix them now in 2.1. Recommendation: (a), widening 3.1 in `tasks.md` (AGENTS.md workflow rule 7 requires the docs in the same PR, which holds because 3.1 is on this branch). Confirm.
- `get_recorder` test: assumes `Settings.llm` / `Settings.embeddings` are optional strings (`None` when unset), per the `or ""` in today's code; the test builds `Settings` the way `tests/test_settings.py` does (to check at execute time).
- No unverified library behaviour.

## Decisions (approved)
- New `tests/test_conversations_record_turn.py` approved. 2.2 wording changed in `tasks.md` (2.1 removes the #93 allowlist entry). Docs left to 3.1, which now lists the exact lines (found two more: overview 17 and 156, guide 311). `get_recorder` keeps `or ""`, matching HEAD's `Recorder` (stored value for unset settings is `""`). The no-internal-id API test walks nested objects: no integers anywhere, and `id` keys only with `col_` public ids.
