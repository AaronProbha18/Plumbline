## Task
1.3 `record_turn` and the thin `Recorder` in the service, with today's transaction and the `record_answer` call; values passed in, not `Settings`. Unit tests: new vs resume, scope passed to `touch`, and a raising `record_answer` fake leaves `touch` uncalled and the transaction rolled back.

## Scope
- Add to `features/conversations/service.py` (guides read: `docs/guides/backend-development-guide.md` sections 1-3 and 8, ADR 0005 incl. the Autocommit paragraph; sources: `Recorder` in `api/deps.py`, `record_answer` in `plumbline/feedback.py`, `features/chat/routes.py` and `tests/test_chat_api.py::FakeRecorder` for the call contract):
  - `from plumbline.feedback import record_answer` (module-level name, so tests replace `service.record_answer`) and `from plumbline.core.ids import new_public_id`.
  - `record_turn(conn, question, result, *, threshold, chat_model, embedding_model, conversation_id=None, scope=None) -> tuple[str, str]`, today's `Recorder.__call__` body, unchanged in order and arguments:
    ```python
    with conn.transaction():
        if conversation_id is None:
            conv_id = repo.insert(conn, public_id := new_public_id("conv"), _title_from_question(question))
            conversation_id = public_id
        else:
            conv_id = repo.resolve(conn, conversation_id)
        answer_id = record_answer(conn, question, result, chat_model=..., embedding_model=..., threshold=..., conversation_id=conv_id, scope=scope)
        repo.touch(conn, conv_id, scope)
    return answer_id, conversation_id
    ```
    The internal `conv_id` stays inside the function; only `(answer_id, public conversation id)` is returned. Nothing is caught inside the transaction (ADR 0005 Autocommit rule).
  - `class Recorder`: `__init__(conn, chat_model, embedding_model)`, `resolve(conversation_id) -> bool` (`repo.resolve(...) is not None`), `__call__(question, result, threshold, conversation_id=None, scope=None)` delegating to `record_turn` with keywords. No `Settings` import in the service.
- Old `plumbline/conversations.py`, `api/deps.py` `Recorder`, routes and the chat route stay as they are, so the live path is unchanged until 2.1.

## Not in scope
- `api/deps.py` (`get_recorder`, removing `Recorder` and its `ponytail:` note), routes, deleting the old module, switching test imports (2.1).
- `test_boundaries.py`: `FEATURE_PACKAGES` is `["collections"]` only, so `service.py` here is not yet checked and `plumbline.feedback` raises no failure now. `LEGACY_SERVICE_IMPORTS` and adding `conversations` to `FEATURE_PACKAGES` are 2.2.
- Moving or changing `record_answer` (#95), chat's own 404 via `recorder.resolve` (#98), docs (3.1).

## Files
| File | Change |
| --- | --- |
| `backend/src/plumbline/features/conversations/service.py` | add imports, `record_turn`, `Recorder` |
| `backend/tests/test_conversations_service.py` | add unit tests below (no Postgres) |
| `openspec/changes/conversations-package/design.md` | reword the #95 note: `record_answer` currently opens its own transaction, nested as a savepoint in `record_turn`'s; #95 removes it |

## Tests
Extend `test_conversations_service.py`: the existing `FakeRepo` (add return values for `insert`, `resolve`), `monkeypatch.setattr(service, "record_answer", fake)`, and a `FakeConn` whose `transaction()` is a context manager recording `"enter"` and `("exit", exc_type)`; rows keep tz-aware `datetime`s where used.
- New conversation: `conversation_id=None` -> `repo.insert` called once with a `conv_`-prefixed id and the title from the question (long question cut at 80 + `…`); `record_answer` gets the internal id returned by `insert`, `question`, `result`, `chat_model`, `embedding_model`, `threshold`, `scope` as keywords; returns `(answer_id, that same conv_ public id)`; call order `insert`, `record_answer`, `touch`; the transaction entered once and exited without exception; the internal id is not in the return value.
- Resume: `conversation_id="conv_a"` -> `repo.resolve` called, `insert` not called; `record_answer` gets the resolved internal id; returns `(answer_id, "conv_a")`.
- Scope: `touch` receives the internal id and the same `scope` list (and `None` when no scope).
- Failure: a `record_answer` fake that raises -> the exception propagates, `touch` is not in the calls, and the `FakeConn` transaction exited with that exception type (rollback). Applies to a new conversation too (the insert call happened, but inside the rolled-back transaction).
- `Recorder`: `resolve` true/false from `repo.resolve`; `__call__("q", result, 0.3, "conv_a", scope)` ends in `record_turn` with `threshold=0.3` and the model ids given at construction (assert via the `record_answer` fake).
- Unknown id: `resolve` returns `None` -> `record_answer` gets conversation id `None` and `touch(None, ...)` is still called. Pinned by a test; a `ponytail:` comment at that branch says to raise `NotFound` when #98 moves the check.
- `FakeConn.transaction()` is re-entrant (records enter/exit with depth and exception type); the `record_answer` fake opens a nested transaction like the real one. The raising test asserts the OUTER transaction (depth 1) exits with that exception and `touch` is uncalled.
- Real rollback of the SQL (no conversation left when recording fails) stays covered by the existing `test_recorder_failure_leaves_no_conversation` against the old `Recorder`, and moves with 2.1.

## Checks to run
From `backend/` (Windows: `python -m pytest`, per AGENTS.md):
- `uv run ruff check . && uv run ruff format --check .`
- `uv run python -m pytest tests/test_conversations_service.py tests/test_boundaries.py -q`
- `uv run python -m pytest -q` (full suite; nothing imports the new `record_turn` yet)

## Risks / Questions
- **Unknown id on resume is not guarded.** Today `Recorder` passes `repo.resolve(...)` straight through; an unknown `conversation_id` gives `conv_id = None`, `record_answer` then inserts an answer with no conversation and `touch(None)` updates nothing. The chat route prevents this with its `recorder.resolve` 404 check, so it is unreachable via the API. Plan preserves it as is (task says keep today's logic). Option: raise `NotFound` in `record_turn` for an unknown id (behaviour change, more correct once chat's check moves in #98). Recommendation: preserve now, raise when #98 lands. Confirm.
- (Decided: preserve both this and the unknown-id behaviour.) **`record_answer` opens its own `conn.transaction()`** inside the outer one, so today it is a savepoint, and a failure rolls back both. Preserved. design.md's constraint for #95 (`record_answer` must not open its own transaction) is therefore not true yet; the fake in our tests cannot show this, and the Postgres test above does.
- **`record_answer` is imported by name**, so the 1.3 test replaces `service.record_answer` rather than the module attribute `feedback.record_answer`. Fine for a temporary legacy import, and `LEGACY_SERVICE_IMPORTS` in 2.2 names it.
- Import chain: `service` -> `plumbline.feedback` -> `unanswered` -> `graph`; none of these imports conversations or `api.deps`, so no cycle (`deps.py` already imports `feedback`). The full suite confirms it.
- Positional compatibility: `Recorder.__call__` keeps the positional order `(question, result, threshold, conversation_id, scope)` that the chat route and `FakeRecorder` use.
- No unverified library behaviour: `psycopg` `conn.transaction()` is already used the same way today.
