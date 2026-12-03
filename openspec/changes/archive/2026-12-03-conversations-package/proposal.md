Issue: #93

Follows ADR 0005 ("Anatomy of a feature package", set by #92), migration step 5.

## Why

`conversations.py` mixes rules and raw SQL, and recording a chat turn lives in `api/deps.py` as `Recorder`, so neither can be tested without Postgres and the turn write has no feature owner.

## What Changes

- `features/conversations/` gets the four ADR 0005 files:
  - `repo.py`: today's SQL (`create`, `resolve`, `touch`, `list_all`, `get`, `rename`, `delete`), dataclass rows.
  - `service.py`: title rules, `InvalidTitle(InvalidInput, ValueError)`, `NotFound("Conversation not found")`, and `record_turn(conn, question, result, *, threshold, chat_model, embedding_model, conversation_id=None, scope=None) -> tuple[str, str]`, today's `Recorder` logic inside the same `conn.transaction()`. A thin `Recorder` class wraps it with the same call signature.
  - `routes.py`: calls the service only, no `HTTPException`.
  - `schemas.py`: request models only (response models deferred to #109).
- Boundary with chat (settles #98): conversations owns the `conversations` table and the turn write; chat runs the graph and SSE and calls only `conversations.service`.
- `api/deps.get_recorder` builds the service's `Recorder` from `Settings` values (`llm`, `embeddings`); the chat route and its test overrides are unchanged. The old `ponytail:` note on `Recorder` is removed.
- `record_turn` still calls `plumbline.feedback.record_answer`: a temporary entry in a new, separate `LEGACY_SERVICE_IMPORTS` allowlist, owned by #95, checked under the same three rules as the routes allowlist.
- `plumbline/conversations.py` is deleted with no re-export.
- Docs: architecture overview module table; ADR 0005 notes the service allowlist.

## Non-Goals

- Changing behaviour, URLs, responses or SQL results; response models (#109); moving `record_answer` (#95); chat's own 404 check (#98); other features.

## Capabilities

### New

- none

### Modified

- none (behaviour-preserving refactor; archived with `--skip-specs`)

## Risk

| Area | Yes/No | Note |
| --- | --- | --- |
| Answer quality (retrieval, ranking, chunking, embeddings, prompts, graph) | No | The recorded answer row is written with the same values. |
| Connector / ingestion | No | |
| Auth / document ACLs | No | |
| Public API or stream contract | No | Bodies, statuses and the OpenAPI fixture stay identical. |
| Persistence / migration | No | Same SQL, same transaction boundary. |
| New external dependency or service | No | |

## Impact

`backend/src/plumbline/features/conversations/{routes,service,repo,schemas}.py`, removed `backend/src/plumbline/conversations.py`, `api/deps.py`; backend tests (`test_boundaries.py`, service unit tests, import paths); `docs/adr/0005-backend-feature-packages.md`, `docs/architecture/overview.md`.
