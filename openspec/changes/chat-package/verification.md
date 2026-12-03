## Checks Run

| Command | Result |
| --- | --- |
| `uv run ruff check .` (backend) | All checks passed |
| `uv run ruff format --check .` (backend) | 126 files already formatted |
| `uv run python -m pytest -q -rs` (backend) | 474 passed, 1 skipped |
| `uv run python -m pytest tests/test_conversations_record_turn.py -v -rs` | 3 passed, none skipped: the Postgres-backed tests RAN |
| `openspec validate chat-package` | valid |
| `mkdocs build --strict` | built, no warnings beyond the mkdocs-2 notice |
| Frontend / drift check | N/A: no frontend files or `db-change`; no Alembic revision |

The one skip: `tests/test_models.py:67`, "needs Ollama on localhost:11434 and PLUMBLINE_LLM/EMBEDDINGS=ollama:*". Pre-existing; not touched by this change.

## Scenario Coverage

The change has no `specs/` delta (internal refactor), so there are no `#### Scenario:` entries. The design's test list maps to `tests/test_chat_service.py` (unknown conversation, empty scope, scoped refusal, graph raises, recorder raises, recorder raises `NotFound`, citations without `filename`, delta split, scoped search) and `tests/test_conversations_service.py` (`..._unknown_conversation_id_raises_and_records_nothing`). `tests/test_chat_api.py` and the OpenAPI fixture are unchanged and pass.

Gap (not a failure): `test_conversations_record_turn.py` has no case for an unknown `conversation_id`, so the new `NotFound` and its rollback are proven only against a fake repo, not Postgres. It does prove the existing rollback (`test_recorder_failure_leaves_no_conversation`).

## Eval Results

N/A per eval-plan.

## Deviations

- Failure path streams only `error` (no `done`), as today; design and proposal wording corrected to match.
- Chat route's `("plumbline.graph", "#98")` entry removed in task 2.1, not 2.2, to keep each commit green; `tasks.md` reworded.

## Verdict

PASS
