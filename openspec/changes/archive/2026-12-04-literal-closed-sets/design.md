## Context

Triage inventory (2026-12-04):

| Field | Values | Closed by |
| --- | --- | --- |
| jobs `kind` | `recheck_all` | CHECK `jobs.kind` (0008) |
| jobs `state` | `queued`, `running`, `succeeded`, `failed` | CHECK `jobs.state` (0008) |
| feedback `reason`; unanswered `feedback_reason` | `wrong`, `incomplete`, `wrong_source`, `should_have_answered`, `other` (or null) | CHECK `feedback.reason` (0002) |
| unanswered `dismissal_reason`; `DismissRequest.reason` | `fixed`, `not_a_problem`, `other` (or null) | CHECK `unanswered_questions.dismissal_reason` (0004) |
| unanswered `reason` | `not_in_documents`, `marked_wrong` | SQL `CASE` in `features/unanswered/repo.py` |
| quality `result`, connector `result` | `PASS`, `FAIL` | `load_quality` / `_connector` reject anything else |
| model `status` | `active`, `unavailable` | `model_status.check_chat_model` (every return checked) |
| health `status` | `ok` | constant in `features/system/routes.py` |

## Decisions

### Where each `Literal` lives

ADR 0005 lets a `schemas.py` import only `pydantic` and `core`; #109 (decision E) duplicated models rather than import across features. So:

- A set used by one feature lives in that feature's `schemas.py` (`DismissalReason` and `UnansweredReason` in unanswered; the jobs, quality and system sets in theirs).
- A set shared across features lives in `core/vocab.py`. Only `FeedbackReason` qualifies (feedback's request, unanswered's response). #130 deleting `core/types.py` does not affect a new module.
- Alternatives: a copy per feature plus an equality test (a third drift test for what one import does); importing between features' schemas (loosens the ADR as a side effect).
- Guard: `test_boundaries.py` gains a test that no feature `schemas.py` imports `plumbline.features.<other>.schemas`. The existing test bans only `psycopg` and `repo`, so it is looser than the ADR. Show it failing once with a deliberate cross-feature import, then revert.
- ADR 0005 anatomy section gains: "Sets shared across features live in `core`."

### Drift test reads the database

```python
def check_values(conn, table: str, column: str) -> set[str]:
    """The quoted values of the CHECK on `table.column`, from pg_get_constraintdef."""
```

- Query `pg_constraint` (`contype = 'c'`) for the table, take the definition that mentions the column with `= ANY (ARRAY[...])` (Postgres's rendering of `IN (...)`), extract the quoted literals.
- Assert `check_values(...) == set(get_args(Literal))` for the four CHECK-backed sets. Uses the migrated test database (`migrate` fixture), so it reads what Alembic created, not the migration text.
- `feedback.reason` has a second CHECK (`reason IS NULL OR rating = 'down'`) with no quoted values; select the one with `ANY`.
- **Alternative**: parse the migration files. Rejected: a later `ALTER` would be missed.
- **Unverified**: the exact `pg_get_constraintdef` text; confirm during execution and adjust the pattern, not the approach.

### Producer tests for code-closed sets

- unanswered `reason`: create one refused question and one thumbs-down question, list them, assert each `reason` is in `get_args(UnansweredReason)` and both values occur.
- quality `result`: covered by the existing fixtures (`both_pass`, `docx_fails_faithfulness`); assert `result` and each connector `result` are in `EvalResult`.
- model `status`: monkeypatch each branch of `check_chat_model` (not configured, Ollama installed / not installed / unreachable, generic provider ok / unreachable, exception) and assert each status is in the `Literal`.
- health: `GET /health` status is `ok`.

### OpenAPI

Regenerate `tests/fixtures/openapi.json`. Response component schemas gain `enum` (Pydantic may render a one-value `Literal` as `const`; unverified, record what it emits). `test_openapi_only_gained_response_models_since_109` and `test_openapi_kept_every_schema_since_109` compare the pre-#109 snapshot, which holds only request schemas; their values do not change, so both should stay green. If either fails, stop and ask; do not edit the snapshot.

### Byte test

Unchanged. `Literal` and `str` serialize identically, so it stays green and proves no body changed.

## Risks

- A `Literal` narrower than its producer returns a 500 for a valid row. Guarded by the drift test (CHECK-backed) and the producer tests (code-closed).
