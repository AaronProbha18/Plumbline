## Checks Run

Run from `backend/` unless noted, in this session, on the branch after the #95 rebase.

| Command | Result |
| --- | --- |
| `uv run ruff check .` | All checks passed |
| `uv run ruff format --check .` | 122 files already formatted |
| `uv run pytest -q -rs` | 461 passed, 1 skipped (`tests/test_models.py:67`, needs Ollama; same skip as baseline) |
| `openspec validate documents-package` (repo root) | valid |
| `openspec validate --all` (repo root) | 20 passed, 0 failed |
| `mkdocs build --strict` (repo root) | built, no warnings |

Not run: frontend checks (no frontend files touched); datamodel drift check (no `db-change` label, no Alembic revision).

Boundary demonstrations (task 2.2) were run by the implementing sub-agent, not re-run by rag-verify. Reported result: 13 deliberate bad imports each failed the intended `test_boundaries.py` test and were reverted, including `plumbline.ingestion` imported by `features/documents/service.py` with its `("plumbline.ingestion", "#99")` entry removed (fails naming `plumbline.ingestion`), and the sibling-prefix `plumbline.ingestionx` case.

## Scenario Coverage

No delta specs in this change (behaviour-preserving refactor). Behaviour is pinned by the existing `test_documents_api.py` suite, the OpenAPI fixture, `test_duplicate_upload_200`, the exact-body assertions in `test_samples_dir_missing_404` and `test_unknown_collection_is_404_before_ingestion`, and the new `test_documents_service.py` unit tests.

| Spec scenario | Test |
| --- | --- |
| N/A (no specs) | N/A |

## Eval Results

N/A per eval-plan.

## Deviations

- Task 2.1 removed the three documents route entries from `test_boundaries.py` (task 2.2 lists this) because the stale-entry test fails otherwise.
- After the #95 rebase, feedback's `#95` legacy entries were not kept: main had removed them and keeping them fails the stale-entry test.
- Prefix matching uses main's existing `_in` helper everywhere, not a new constant.

## Verdict

PASS
