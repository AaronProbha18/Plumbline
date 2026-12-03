## Context

On `main` after #93 (and #94 once merged): `features/feedback/routes.py` calls `plumbline/feedback.py` through a routes allowlist entry owned by #95 and raises `HTTPException(404, "Answer not found")`. `features/conversations/service.py` imports `record_answer` from it under a `LEGACY_SERVICE_IMPORTS` entry owned by #95. `record_answer` wraps its insert and `ensure_row` in `conn.transaction()`, which nests as a savepoint inside `record_turn`'s transaction. `save_feedback` opens its own transaction. The `plumbline-feedback-export` entry point is `plumbline.feedback:main`, which reads the URL through `plumbline.db.database_url` and defaults to `Path(__file__).parents[3] / "evals" / "feedback" / "candidates.yaml"`.

## Decisions

### `record_answer` opens no transaction (triage decision 1)

- **Choice**: Drop the `with conn.transaction():`. The docstring says the caller owns the transaction. The insert and `ensure_row` run on the caller's connection as they are.
- **Evidence**: `git grep record_answer` outside tests, docs and openspec on `main` finds one production caller, `features/conversations/service.py` `record_turn`, which already opens `conn.transaction()`. Task 1.1 repeats the grep after the rebase; a second caller stops the task.
- **Effect on tests**: direct callers on autocommit connections get the same rows, committed by two statements instead of one.
- **Rollback proof**: `test_conversations_record_turn.py::test_recorder_failure_leaves_no_conversation` (Postgres-backed) runs in this PR and `verification.md` records that it passes: it is the real check that `record_turn`'s one transaction rolls back the answer and the conversation together now that no savepoint sits between them.

### `save_feedback` owns its transaction (triage decision 2)

- **Choice**: The service keeps `with conn.transaction():` around `repo.upsert_feedback` and `ensure_row`. No database error is caught inside it (the upsert is `ON CONFLICT`), so the ADR's savepoint rule does not apply.

### Not found (triage decision 3)

- **Choice**: `save_feedback` raises `NotFound("Answer not found")` and returns `None`. `test_feedback_api.py::test_unknown_answer_404_reveals_nothing` already asserts the body.

### Tests that change shape (triage decision 4)

- `test_feedback_export.py` line 43: `assert save_feedback(conn, req)` becomes `save_feedback(conn, req)`.
- `test_unanswered.py` line 249: `assert not save_feedback(...)` becomes `with pytest.raises(NotFound): save_feedback(...)`.
- `test_conversations_service.py` line 211: the fake `record_answer` no longer opens a transaction; its docstring says the real one runs in the caller's.
- `verification.md` maps each old form to its new one.

### Export command (triage decision 5)

- **Choice**: `features/feedback/cli.py` holds `DEFAULT_OUT` and `main`. `main` opens `psycopg.connect(Settings.from_env().database_url, connect_timeout=5)`, calls `service.export_candidates(conn)` and writes the YAML exactly as today. `DEFAULT_OUT = Path(__file__).parents[5] / "evals" / "feedback" / "candidates.yaml"` (the file is two levels deeper); a test asserts it equals the repo's `evals/feedback/candidates.yaml`. `pyproject.toml`: `plumbline-feedback-export = "plumbline.features.feedback.cli:main"`.
- **Why `Settings`**: Since #91 `Settings` is the only owner of the environment, and a composition root reads it directly.
- ADR 0005 names `cli.py` as a third kind of composition root, beside `api/app.py` and `evals/runner.py`.
- The PR body says the command name is unchanged and that an editable install must be re-synced for the new entry point.

### Layers (triage decision 6)

- `repo.py`: `insert_answer(conn, public_id, question, answer, abstained, citations_json, chat_model, embedding_model, threshold, conversation_id, scope_json) -> None`, `upsert_feedback(conn, answer_public_id, rating, reason, comment) -> int`, `list_feedback_rows(conn) -> list[FeedbackRow]`. SQL text unchanged.
- `service.py`: the rules and `NotFound`; calls `repo.<function>(conn, ...)` through the module and `unanswered_service.ensure_row(conn, answer_public_id)`.
- `schemas.py`: `FeedbackRequest`.
- `conversation_id` stays an internal `int` passed between services; it never leaves the backend.

### Boundaries (triage decision 7)

- Remove `"features/feedback/routes.py": {("plumbline.feedback", "#95")}` and `"features/conversations/service.py": {("plumbline.feedback", "#95")}`; add `feedback` to `FEATURE_PACKAGES`. `cli.py` gets no rule until #102.

### Unit tests (triage decision 8)

- Fake `repo` and fake `ensure_row` via `monkeypatch`, and a fake connection whose `transaction()` records entry. No Postgres. Cases:
  - `record_answer` opens no transaction, copies four citation keys, calls `ensure_row` only for an abstention, leaves a `None` scope NULL, returns an `ans_` id;
  - `save_feedback` raises `NotFound("Answer not found")` when the upsert hits no row, calls `ensure_row` only on a found thumbs-down, and runs inside one transaction;
  - `export_candidates`: `answerable` is `not abstained` for up, `True` with no supporting for `should_have_answered`, `None` otherwise; supporting stems come from the filenames.

## Interfaces

```python
# features/feedback/service.py
def record_answer(conn, question: str, result: dict, *, chat_model: str,
                  embedding_model: str, threshold: float,
                  conversation_id: int | None = None,
                  scope: list[dict] | None = None) -> str: ...  # no transaction
def save_feedback(conn, req: FeedbackRequest) -> None: ...       # NotFound
def export_candidates(conn) -> list[dict]: ...

# features/feedback/cli.py
DEFAULT_OUT: Path
def main(argv: list[str] | None = None) -> int: ...
```

## Data

none

## Risks / Open Questions

- An editable install keeps the old entry point until it is re-synced; the command fails with `ModuleNotFoundError` until then.
- ADR 0005 has no "Amended" line today (no ADR does); this change adds one under Status.
