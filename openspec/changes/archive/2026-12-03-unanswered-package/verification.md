## Checks Run

| Command | Result |
| --- | --- |
| `uv run ruff check .` (backend) | All checks passed |
| `uv run ruff format --check .` (backend) | 114 files already formatted |
| `uv run python -m pytest -q` (backend, Postgres up in Docker) | 439 passed, 1 skipped (baseline before change: 413 passed, 1 skipped). OpenAPI fixture and `test_recheck_pipeline_failure_is_503_and_writes_nothing` unchanged and passing |
| `npm run lint` (frontend) | oxlint ran, no errors |
| `npm run build` (frontend) | built; only a chunk-size advisory |
| `npm test` (frontend) | 54 files, 445 tests passed |
| `openspec validate unanswered-package` | Change is valid |
| `openspec validate --all` | 20 passed, 0 failed |
| `mkdocs build --strict` (run by the executor during 3.1, not re-run here) | passed, MkDocs 2 warning only |
| Drift check | N/A: no `db-change` label, no Alembic revision, no data model change |

## Scenario Coverage

No delta specs in this change (`specs/` does not exist); there are no `#### Scenario:` entries to map. Behaviour preservation is covered by the unchanged API tests plus the old-to-new test map below.

| Old test | New form |
| --- | --- |
| `test_dismiss_unknown_id`, `test_restore_unknown_id` (`test_unanswered.py`) | `pytest.raises(NotFound)` |
| `test_dismiss_refused_needs_no_reason`, `test_dismiss_marked_wrong_requires_reason_and_stores_it`, `test_latest_event_decides_the_reason_rule`, `test_restore_returns_the_group_with_its_full_count` | truthy `assert dismiss/restore(...)` became a plain call |
| `test_invalid_days_is_422` (`days=5` body) | `test_days_5_names_the_allowed_values` asserts `{"detail": "days must be 7, 30 or 90"}` |
| `test_recheck_pipeline_failure_is_503_and_writes_nothing` | unchanged; asserts `(503, {"detail": "Re-check failed"})` |
| (new) service unit tests | `test_unanswered_service.py`: days rule, split/counts/cap, reason rule, not-found, cited recheck resolves with first citation, refusal stamps and a later cited recheck resolves, raising graph gives `Unavailable("Re-check failed")` with no write |
| (new) `Unavailable` | `test_core_errors.py` (base class), `test_error_map.py::test_unavailable_503` (status, exact body, no internals), `test_boundaries.py` `_CORE_ERRORS` |

## Eval Results

N/A per eval-plan (behaviour-preserving move; retrieval, prompts and graph unchanged).

## Deviations

- Routes entry in `LEGACY_ROUTE_IMPORTS` dropped in 2.1 instead of 2.2 to keep the suite green per commit; `tasks.md` 2.2 reworded.
- `service.py` imports its own `schemas.DismissRequest`; the boundary test and ADR 0005 now allow a feature service to import its own `schemas`. Confirmed by the reviewer.
- New `test_days_5_names_the_allowed_values` instead of editing the parametrized `test_invalid_days_is_422`.
- `recheck` returns `dict` (not `dict | None`); `NotFound` is raised after the `try`.
- Extras beyond `tasks.md`: `test_core_errors.py` import switch, two `overview.md` flow lines, `Unavailable` in `_CORE_ERRORS`, `test_core_errors.py` and `test_error_map.py` (commit `bd78ece`).
- No standalone repo SQL test; the Postgres-backed `test_unanswered*.py` run every query through the routes.

## Verdict

PASS
