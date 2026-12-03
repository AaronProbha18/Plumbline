## Context

On `main` after #93: `features/unanswered/routes.py` calls `plumbline/unanswered.py` through a routes allowlist entry owned by #94. The routes raise `HTTPException(422, "days must be 7, 30 or 90")` and `HTTPException(404, "Not found")` three times, and re-check wraps the whole call in `except Exception`, logs, and returns `HTTPException(503, "Re-check failed")`. `unanswered.py` imports `build_graph` from `plumbline.graph`, and `feedback.py` imports its `ensure_row`.

## Decisions

### 503 through the error map (triage decision 1)

- **Choice**: `core/errors.py` adds `class Unavailable(PlumblineError)`; `api/errors.py` maps it to 503. `service.recheck` wraps the key lookup, latest-question lookup, graph call and outcome write in `try: ... except Exception:` (not `BaseException`), calls `log.exception("re-check failed")`, and raises `Unavailable("Re-check failed") from exc`. An unknown or dismissed id is detected inside the `try` but `NotFound("Not found")` is raised after it, so it is never turned into a 503, while a database error during the lookups still becomes 503 as today.
- **Why**: Keeps the ADR rule "routes have no `try`" without exceptions; the next feature with an outside dependency reuses `Unavailable`.
- **Evidence**: `test_unanswered_api.py::test_recheck_pipeline_failure_is_503_and_writes_nothing` already asserts `(503, {"detail": "Re-check failed"})` and that nothing is written; it must pass unchanged.

### Graph access (triage decision 2)

- **Choice**: `service.py` does `from plumbline.graph import build_graph` and calls `build_graph(retriever, llm, threshold).invoke({"question": ...})`. `LEGACY_SERVICE_IMPORTS` gains `"features/unanswered/service.py": {("plumbline.graph", "#99")}`. The route passes `retriever`, `llm` and `settings.abstain_threshold` as values.
- **Why**: `answering/` does not exist until #99; an entry with an owning issue keeps the exception visible and fails once stale.

### `days` rule (triage decision 3)

- **Choice**: `service.list_groups` raises `InvalidDays(InvalidInput)` with the exact text `days must be 7, 30 or 90` when `days not in (None, 7, 30, 90)`. The query parameter stays `int | None`.
- **Rejected**: a `Literal` query type, which changes the 422 body shape and the OpenAPI schema.

### Not found (triage decision 4)

- **Choice**: `dismiss`, `restore` and `recheck` raise `NotFound("Not found")`; `dismiss` and `restore` return `None`. API tests assert the body text (already true for all three).

### Tests that change shape (triage decision 5)

- `tests/test_unanswered.py`: `test_dismiss_unknown_id` and `test_restore_unknown_id` become `pytest.raises(NotFound)`; the truthy `assert dismiss(...)` / `assert restore(...)` in `test_dismiss_refused_needs_no_reason`, `test_dismiss_marked_wrong_requires_reason_and_stores_it`, `test_latest_event_decides_the_reason_rule` and `test_restore_returns_the_group_with_its_full_count` become plain calls. `verification.md` maps each old test to its new form.

### `ensure_row` (triage decision 6)

- **Choice**: `service.ensure_row(conn, answer_public_id)` calls `repo.ensure_row` and nothing else; `feedback.py` imports it. It opens no transaction: `feedback.py` calls it inside its own `conn.transaction()` (the same constraint posted on #95 for `record_answer`).

### Layers (triage decision 7)

- `repo.py`: one function per query, SQL text copied unchanged (the `_KEY`, `_REFUSED`, `_EVENT` fragments and `_QUERY` move with it). `list_rows(conn, days)` returns frozen `Group` rows with the ten fields `list_groups` returns today; the other functions return a key, a bool, a question string or a rowcount-derived bool.
- `service.py`: the rules and errors; calls the repo as `repo.<function>(conn, ...)`. No transactions (connections are autocommit; dismiss's read-then-update stays non-atomic, as today).
- `schemas.py`: `DismissRequest`. Routes keep `request or DismissRequest()`.
- Read-only joins across features: the repo SQL reads `answers`, `feedback` and `documents`. ADR 0005 gets a note that a feature repo may read another feature's tables in read-only joins but never writes them.

### Unit tests (triage decision 8)

- Fake `repo` (via `monkeypatch.setattr(service, "repo", ...)`) and fake `build_graph` (via `monkeypatch.setattr(service, "build_graph", ...)`), dummy connection, no Postgres. Cases:
  - invalid `days` raises `InvalidDays` with the exact text;
  - open/dismissed split, counts cover both, items capped at `LIMIT`;
  - reason required only when the latest event is Marked wrong;
  - `NotFound` for unknown ids (dismiss, restore) and for unknown or dismissed ids (re-check);
  - a cited answer resolves with the first citation's document and title;
  - a refusal re-check stamps `last_rechecked_at` and does not resolve; a later cited re-check of the same group still resolves it;
  - a raising graph gives `Unavailable("Re-check failed")` with no repo write.

## Interfaces

```python
# features/unanswered/service.py
LIMIT = 100
class InvalidDays(InvalidInput): ...
class ReasonRequired(InvalidInput): ...
def ensure_row(conn, answer_public_id: str) -> None: ...
def list_groups(conn, days: int | None, dismissed: bool = False) -> dict: ...  # InvalidDays
def dismiss(conn, public_id: str, req: DismissRequest) -> None: ...          # NotFound, ReasonRequired
def restore(conn, public_id: str) -> None: ...                                # NotFound
def recheck(conn, public_id: str, retriever, llm, threshold: float) -> dict: ...  # NotFound, Unavailable

# core/errors.py
class Unavailable(PlumblineError): ...
```

## Data

none

## Risks / Open Questions

- `build_graph` is imported from the flat `graph.py` until #99; the service allowlist makes that visible.
- `ensure_row` is called from the flat `feedback.py` until #95.
