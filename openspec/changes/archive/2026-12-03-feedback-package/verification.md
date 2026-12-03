## Checks Run

All run in this session on branch `refactor/95-feedback-package`.

| Command | Result |
| --- | --- |
| `uv run ruff check .` (backend/) | All checks passed |
| `uv run ruff format --check .` (backend/) | 118 files already formatted |
| `uv run python -m pytest -q -rs` (backend/; `uv run pytest` hits the uv trampoline error, AGENTS.md) | 451 passed, 1 skipped (`test_models.py:67`, needs Ollama); Postgres was up, so db tests ran |
| `uv run python -m pytest tests/test_conversations_record_turn.py::test_recorder_failure_leaves_no_conversation -q` | 1 passed. This is the real proof that `record_turn`'s one transaction rolls back the answer and the conversation together now that `record_answer` opens no savepoint |
| `uv run python -m pytest tests/test_openapi_contract.py tests/test_feedback_service.py -q` | 12 passed (OpenAPI fixture unchanged; 11 new service unit tests) |
| `uv run python -m pytest tests/test_boundaries.py -q` | 16 passed. A deliberate `from plumbline import ingestion` in `features/conversations/service.py` failed `test_feature_service_imports_only_what_adr_0005_allows` ("imports ['plumbline.ingestion']"); reverted |
| `openspec validate feedback-package` | Change is valid |
| `openspec validate --all` | 20 passed, 0 failed |
| `mkdocs build --strict` | Built, no errors |
| `uv run plumbline-feedback-export --help` | Prints usage with `[--out OUT]`; installed entry point is `plumbline.features.feedback.cli:main` |
| `git grep -n "record_answer" -- backend/src ':!*tests*'` | `conversations/service.py:8` (import), `:117` (the call in `record_turn`); `feedback/service.py:15` (definition). One production caller: `record_turn`, which already opens `conn.transaction()` |
| Confirmed in `features/feedback/cli.py:23` | `psycopg.connect(Settings.from_env().database_url, connect_timeout=5)` |
| Drift check | N/A: no `db-change`, no migration, SQL text unchanged |
| Frontend lint/build/test, datamodel `make validate test` | Not run: no frontend or datamodel file changed |

## Scenario Coverage

No spec deltas (behaviour-preserving refactor, archived with `--skip-specs`), so no `#### Scenario:` to map. Behaviour is held by the existing tests (`test_feedback.py`, `test_feedback_api.py`, `test_feedback_export.py`, `test_unanswered*.py`, `test_openapi_contract.py`), which pass.

Test changes that changed shape (old form -> new form):

| Test | Old | New |
| --- | --- | --- |
| `test_feedback_export.py` ~line 43 | `assert save_feedback(conn, req)` | `save_feedback(conn, req)` (returns `None`) |
| `test_unanswered.py` ~line 249 | `assert not save_feedback(...)` | `with pytest.raises(NotFound): save_feedback(...)` |
| `test_conversations_service.py` ~line 211 | fake `record_answer` opened a transaction | fake opens none; docstring says the real one runs in the caller's |
| `test_conversations_service.py::test_record_turn_new_conversation` | `conn.events` expected the savepoint at depth 2 | `[("enter", 1), ("exit", 1, None)]` (approved, decision 14) |
| `test_conversations_service.py::test_record_turn_failure_skips_touch_and_rolls_back_the_outer_transaction` | savepoint at depth 2 | `[("enter", 1), ("exit", 1, RuntimeError)]` (approved, decision 14) |

All other test edits are import-path changes.

## Eval Results

N/A per eval-plan (answers recorded with the same values; retrieval, prompts and graph unchanged).

## Deviations

- Beyond the "test changes limited to import paths" criterion: the five rows above (user-approved).
- Beyond the written spec, user-approved: ADR sentence on `save_feedback`'s own transaction; ADR "Does not change" bullet; overview line 47; guide section 1.2 wording.
- Tasks 2.2 and 2.3 are one commit: either alone fails the stale-entry boundary tests.
- Added, at user request: `test_boundaries.py` now matches whole package names (`_in` helper) so `plumbline.ingestion` no longer passes as `plumbline.ingest`; own commit.
- Editable install: `uv sync` recreated the venv and dropped the ollama extra; contributors re-sync with `uv sync --extra ollama`.

## Verdict

PASS
