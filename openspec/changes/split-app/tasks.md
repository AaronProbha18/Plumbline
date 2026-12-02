## 1. Prerequisite and fixture

- [x] 1.1 Confirm #89 (PR #106) is merged and rebase on `main`. Re-list the routes in `api/app.py` and update the router grouping in `design.md` if any were added. Settle the `system` allowlist owner (design OPEN QUESTION).
- [x] 1.2 Before any split: write `tests/fixtures/openapi.json` from the current app and a test comparing paths, methods, parameters, request bodies, all response statuses and schemas (including #89's error responses) and component schemas, ignoring order. It passes on the unsplit app.

## 2. Split

- [x] 2.1 Move the providers, model caches and `Recorder` (with its `ponytail:` comment naming #98) to `api/deps.py`; switch test imports to `api.deps`. Full suite and 1.2 pass.
- [x] 2.2 Move `system`, `quality`, `feedback` and `conversations` routes into `features/<name>/routes.py` routers included by `create_app()`, keeping handler names. Full suite and 1.2 pass.
- [x] 2.3 Move `documents`, `collections`, `unanswered` and `chat` (with the SSE helpers) routes the same way; `api/app.py` now holds only `create_app()`, router inclusion, `register` from `api/errors.py`, UI serving and `app = create_app()`. Full suite and 1.2 pass.
- [x] 2.4 `test_boundaries.py`: routes files follow ADR 0005 apart from `LEGACY_ROUTE_IMPORTS`; the test fails on an unlisted import, a stale entry, or an entry without `#<number>`. Show each failure once with a deliberate bad case, then remove it. Add a check that `api/app.py` defines no route handler.
- [x] 2.5 Review fixes: `test_app_maps_no_core_error_by_hand` scans `features/*/routes.py` as well as `api/app.py`; the inline request models of `chat`, `collections` and `conversations` move to `features/<name>/schemas.py`. Full suite and 1.2 pass.

## 3. Docs

- [x] 3.1 `docs/architecture/overview.md` (`create_app`, `api/deps.py`, `features/*/routes.py`, the temporary allowlist) and the backend guide's "add a route" steps.
