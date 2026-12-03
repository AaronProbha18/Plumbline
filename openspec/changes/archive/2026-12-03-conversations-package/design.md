## Context

On `main` after #92: `features/conversations/routes.py` calls `plumbline/conversations.py` through a routes allowlist entry owned by #93 and raises `HTTPException(404, "Conversation not found")` three times. `api/deps.py` holds `Recorder` (marked `ponytail:` for #98): inside `conn.transaction()` it creates or resolves the conversation, calls `feedback.record_answer` with `settings.llm`, `settings.embeddings` and the threshold, then calls `touch`. The chat route uses `get_recorder` and `recorder.resolve`; tests override `get_recorder`.

## Decisions

### Chat / conversations boundary (triage decision 1)

- **Choice**: Separate packages. Conversations owns the `conversations` table and the write of a turn (`record_turn`). Chat (#98) runs the graph and SSE and imports only `features.conversations.service`, never its repo.
- **Alternatives**: Merge into `chat` (rejected: chat becomes the largest package, and listing or renaming conversations has nothing to do with running a turn).
- **ADR**: follows ADR 0005.

### `record_turn` takes values, not `Settings` (triage change)

- **Choice**: `record_turn(conn, question, result, *, threshold, chat_model, embedding_model, conversation_id=None, scope=None)`.
- **Why**: A service taking the whole config can come to depend on any of it and is harder to fake. `get_recorder` reads `settings.llm or ""` and `settings.embeddings or ""` and passes them in, as `Recorder` does today.

### `Recorder` kept as a thin wrapper (triage decision 2)

- `Recorder(conn, chat_model, embedding_model)` with `resolve(conversation_id) -> bool` and `__call__(question, result, threshold, conversation_id=None, scope=None)`, delegating to the service. `get_recorder` builds it; the chat route and test overrides are unchanged. The `ponytail:` note pointing at #98 is removed.

### Separate service allowlist (triage decision 3)

- **Choice**: `LEGACY_SERVICE_IMPORTS = {"features/conversations/service.py": {("plumbline.feedback", "#95")}}` in `test_boundaries.py`, separate from `LEGACY_ROUTE_IMPORTS`, checked under the same rules: unlisted imports fail, stale entries fail, every entry needs `#<number>`.
- **Why**: One merged list would hide which layer holds the exception.

### Transaction (triage decision 4)

- `record_turn` keeps today's `with conn.transaction()` around create/resolve, `record_answer` and `touch`: the first service that owns a transaction. No caught database error sits inside it.
- Note for #95 (posted on that issue): `record_answer` currently opens its own transaction, which nests as a savepoint inside `record_turn`'s; #95 removes it so the service owns the commit.

### Errors and 404s (triage decision 5)

- `InvalidTitle` moves to `service.py` with the same bases; the service raises `NotFound("Conversation not found")` for get, rename and delete. Tests assert the body text. Chat's own 404 (via `recorder.resolve`) stays in the chat route until #98.

### Tests (triage decision 6)

- Service unit tests swap `service.repo` and the `record_answer` call for fakes, with a fake connection whose `transaction()` records commit or rollback. Cases: new conversation vs resume; `touch` gets the scope; title rules; and when the `record_answer` fake raises, `touch` is not called and the transaction exits with the exception (rolled back). The SQL stays covered by the Postgres-backed tests.

## Interfaces

```python
# features/conversations/service.py
def record_turn(conn, question: str, result: dict, *, threshold: float,
                chat_model: str, embedding_model: str,
                conversation_id: str | None = None,
                scope: list[dict] | None = None) -> tuple[str, str]: ...
class Recorder:
    def __init__(self, conn, chat_model: str, embedding_model: str): ...
    def resolve(self, conversation_id: str) -> bool: ...
    def __call__(self, question, result, threshold, conversation_id=None, scope=None) -> tuple[str, str]: ...
def list_all(conn) -> list[dict]: ...
def get(conn, public_id: str) -> dict: ...            # NotFound
def rename(conn, public_id: str, title: str) -> dict: ...  # InvalidTitle, NotFound
def delete(conn, public_id: str) -> None: ...         # NotFound
```

## Data

none

## Risks / Open Questions

- `record_answer` is imported from the flat `feedback.py` until #95; the service allowlist makes that visible.
