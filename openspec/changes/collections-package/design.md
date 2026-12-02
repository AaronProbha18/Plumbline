## Context

After #90 and #91, `features/collections/routes.py` exists and calls `plumbline/collections.py` through a `LEGACY_ROUTE_IMPORTS` entry owned by #92. That module holds `list_all`, `create`, `rename`, `delete`, `exists`, `add_document`, `remove_document`, `_both_exist`, `resolve_scope` and `of_documents`, mixing name rules, not-found checks and SQL. Connections are autocommit. `api/errors.py` maps by base class (`InvalidInput` 422, `Conflict` 409, `NotFound` 404). The unique name index is `collections_name_lower`. Callers outside the feature: `api/deps.py` (`resolve_scope`) and `features/documents/routes.py` (`exists`, `add_document`, `of_documents`).

## Decisions

### Service raises `NotFound` with today's messages (triage decision 1)

- **Choice**: Routes stop raising `HTTPException(404, ...)`; the service raises `NotFound("Collection not found")` for get/rename/delete and `NotFound("Not found")` for add/remove membership.
- **Why**: ADR 0005; the #89 map returns the same status and `{"detail": ...}` body. Tests assert both body texts.
- The mismatch between the two messages is kept; unifying them is a separate issue.

### No response models yet (triage decision 2, option B)

- **Choice**: `schemas.py` holds `CollectionRequest` only; routes keep returning dicts, so the #90 OpenAPI fixture stays byte-identical.
- **Alternatives**: Response models now (rejected: changes OpenAPI components on every feature PR).
- **Conditions**: a response-models issue is opened now and linked from this PR; ADR 0005 records "routes return schemas" as temporarily excepted for response bodies, naming that issue.

### `DuplicateKey` in the repo (triage decision 3, revised)

- **Choice**: `repo.py` defines `class DuplicateKey(Exception)`. `insert` and `update_name` catch `psycopg.errors.UniqueViolation`; if `exc.diag.constraint_name == "collections_name_lower"` they raise `DuplicateKey` from it, otherwise re-raise. The service catches `DuplicateKey` and raises `DuplicateName`.
- **Alternatives**: Return `None` (rejected: a rename that updates 0 rows also yields nothing, so not-found and duplicate would be indistinguishable).
- **Why**: No psycopg error escapes as a domain error, and an unrelated unique violation (for example on `public_id`) is never reported as a duplicate name.
- UNVERIFIED - confirm in task 2.1 that `diag.constraint_name` carries the index name for a unique-index violation; a test with a duplicate name asserts it.

### Errors live in the service (triage decision 4)

- `InvalidName(InvalidInput, ValueError)` and `DuplicateName(Conflict, ValueError)` move to `service.py` unchanged; `DuplicateName` keeps its default message. No re-export from the deleted module.

### No transactions added (triage decision 5)

- Autocommit stays. Note for later: once a service opens `conn.transaction()`, a caught `UniqueViolation` inside it aborts the transaction, so the first such change must handle that (savepoint or check-before-insert).

### Fake-repo unit tests (triage decision 6)

- The service calls `repo.<fn>(conn, ...)` via the module, so tests use `monkeypatch.setattr(service, "repo", FakeRepo())` with a dummy connection. Fakes test only the service's rules; the SQL stays covered by the existing Postgres-backed API tests.

### Other callers (triage decision 7)

- `api/deps.py` imports `features.collections.service` (allowed for `api`). `features/documents/routes.py`'s allowlist entry becomes `("plumbline.features.collections.service", "#96")`; the stale-entry check from #90 still applies.

### Anatomy section (triage addition)

- After merge, ADR 0005 gains "Anatomy of a feature package": what each file owns, the `DuplicateKey` translation, and the module-swap test pattern, so #93 to #98 follow a written rule. Done in this PR's last task, before merge, so it reviews with the code.

## Interfaces

```python
# features/collections/repo.py
class DuplicateKey(Exception): ...
@dataclass(frozen=True)
class CollectionRow:
    id: int
    public_id: str
    name: str
    document_count: int
def list_all(conn) -> list[CollectionRow]: ...
def insert(conn, public_id: str, name: str) -> None: ...         # raises DuplicateKey
def update_name(conn, public_id: str, name: str) -> CollectionRow | None: ...  # raises DuplicateKey
def delete(conn, public_id: str) -> bool: ...
# ... one function per remaining query

# features/collections/service.py
def list_all(conn) -> list[dict]: ...
def create(conn, name: str) -> dict: ...                          # InvalidName, DuplicateName
def rename(conn, public_id: str, name: str) -> dict: ...          # + NotFound
def delete(conn, public_id: str) -> None: ...                     # NotFound
def add_document(conn, public_id: str, document_id: str) -> None: ...     # NotFound("Not found")
def remove_document(conn, public_id: str, document_id: str) -> None: ...  # NotFound("Not found")
def exists(conn, public_id: str) -> bool: ...
def resolve_scope(conn, public_ids): ...
def of_documents(conn) -> dict[str, list[dict]]: ...
```

Exact signatures follow today's functions; task 2.1 settles them.

## Data

none

## Risks / Open Questions

- `features/documents/routes.py` checks `exists` then calls `add_document` and expects a boolean; the service's `add_document` now raises `NotFound`. Task 3.1 keeps the documents route's behaviour identical (it already checks `exists` first, so the raise cannot fire there).
