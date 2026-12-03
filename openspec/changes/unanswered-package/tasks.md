## 1. Repo and service

- [x] 1.1 Rebase onto `main` after #93 (PR #111) merges; confirm `LEGACY_SERVICE_IMPORTS` and the conversations package are present and the suite passes before any change.
- [x] 1.2 `features/unanswered/repo.py`: today's SQL, one function per query, frozen dataclass rows, SQL text unchanged. `schemas.py`: `DismissRequest`. Covered by the existing Postgres-backed tests.
- [x] 1.3 `features/unanswered/service.py`: `list_groups` (split, counts, `LIMIT`, `InvalidDays` with text `days must be 7, 30 or 90`), `dismiss` (`ReasonRequired(InvalidInput)`, `NotFound("Not found")`), `restore` (`NotFound`), `ensure_row` pass-through. Unit tests with a fake `repo`, no Postgres: days rule, split/counts/cap, reason rule, not-found.
- [x] 1.4 `core/errors.py` `Unavailable`, mapped to 503 in `api/errors.py`; `service.recheck` through `build_graph` with values passed in, catching `Exception` (not `BaseException`) with `log.exception`, `NotFound` raised outside the `try`. Unit tests with fake `repo` and fake `build_graph`: cited answer resolves with the first citation; a refusal stamps `last_rechecked_at` and leaves the group open, and a later cited re-check still resolves it; a raising graph gives `Unavailable("Re-check failed")` with no repo write.

## 2. Wiring

- [x] 2.1 Routes call the service only (no `try`, no `HTTPException`); `feedback.py` imports `ensure_row` from the service; delete `plumbline/unanswered.py`; tests switch imports (including the `monkeypatch.setattr("plumbline.unanswered.build_graph", ...)` path string in `test_unanswered_api.py`, now `plumbline.features.unanswered.service.build_graph`), and `test_unanswered.py` changes only the six assertions named in `design.md`. Add the exact body `{"detail": "days must be 7, 30 or 90"}` to `test_invalid_days_is_422` for `days=5`. Full suite and the OpenAPI fixture pass unchanged; `test_recheck_pipeline_failure_is_503_and_writes_nothing` passes unchanged.
- [x] 2.2 `test_boundaries.py` (the `features/unanswered/routes.py` routes entry was dropped in 2.1 to keep the suite green): add `"features/unanswered/service.py": {("plumbline.graph", "#99")}` to `LEGACY_SERVICE_IMPORTS`, add `unanswered` to `FEATURE_PACKAGES`, allow a feature service to import its own `schemas`, and add `Unavailable` to `_CORE_ERRORS`. Show each failure once with a deliberate bad import.

## 3. Docs

- [x] 3.1 ADR 0005: `Unavailable` → 503 in the error-map paragraph; a note that a feature repo may read other features' tables in read-only joins but never writes them. `docs/architecture/overview.md`: line 18 (diagram node `unanswered.py`) and line 47 (module table) point at `features/unanswered/`. Grep for any other reference to `plumbline/unanswered.py` or `plumbline.unanswered` and fix it.
