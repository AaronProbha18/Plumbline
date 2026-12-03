## Checks Run

Run from `backend/` unless noted, in this session, on the branch rebased onto `main` after #96 (checks re-run after the review fixes; `ruff format` 124 files, 464 passed, 1 skipped).

| Command | Result |
| --- | --- |
| `uv run ruff check .` | All checks passed |
| `uv run ruff format --check .` | 124 files already formatted |
| `uv run python -m pytest -q -rs` | 464 passed, 1 skipped (`tests/test_models.py:67`, needs Ollama; same skip as baseline) |
| `openspec validate quality-package` (repo root) | valid |
| `openspec validate --all` (repo root) | 20 passed, 0 failed |
| `mkdocs build --strict` (repo root) | built, no warnings |
| `git diff --stat main -- backend/tests/fixtures/openapi.json` | empty: OpenAPI fixture unchanged (also covered by `test_openapi_contract.py` in the full run) |

Not run: frontend checks (no frontend files touched); `scripts/smoke.sh`; datamodel drift check (no `db-change` label, no Alembic revision).

Boundary demonstrations (task 2.2) were run by the implementing sub-agent, not re-run by rag-verify. Reported result: 5 deliberate bad imports each failed the intended `test_boundaries.py` test (1 failed, 16 passed) and were reverted: `import psycopg` in `features/quality/service.py` (plain and under `TYPE_CHECKING`, both fail `test_feature_without_repo_imports_no_psycopg_in_service`), `plumbline.graph` in `service.py`, `plumbline.connectors` and `plumbline.quality` in `routes.py`. The stale-entry failure on the old allowlist entries was the first demo of that rule.

## Scenario Coverage

No delta specs in this change (behaviour-preserving refactor). Behaviour is pinned by `test_quality.py`, `test_connectors_api.py`, `test_ui_mount.py`, the OpenAPI fixture, and the new `test_quality_service.py` (sort by name, `extensions` as list, builtin true for `plumbline.connectors.builtin.x`, false for `builtin_extra` and third-party).

| Spec scenario | Test |
| --- | --- |
| N/A (no specs) | N/A |

## Eval Results

N/A per eval-plan.

## Deviations

- The two stale `LEGACY_ROUTE_IMPORTS` entries were removed in task 2.1 (not 2.2), because the stale-entry test fails otherwise; `tasks.md` 2.2 reworded to match.
- Overview doc references were at lines 44 and 272, not 43 and 269; line 46 also edited.
- ADR 0005 "same four files" sentence reworded, since the new no-`repo.py` bullet contradicted it.

## Verdict

PASS
