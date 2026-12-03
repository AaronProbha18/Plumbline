## 1. Service

- [x] 1.1 Rebase onto `main` after #96 (PR #120) merges; confirm the suite passes before any change.
- [x] 1.2 `features/quality/service.py`: `load_quality` and its constants moved unchanged; `list_connectors` with the whole-segment builtin match. `schemas.py` with a one-line docstring. `test_quality.py` switches its import; new `test_quality_service.py` (no Postgres) with the cases in `design.md`, including `plumbline.connectors.builtin_extra` not builtin.

## 2. Wiring

- [x] 2.1 Routes call the service only; connectors annotated `dict[str, Any]`; delete `plumbline/quality.py`. Full suite, `test_connectors_api.py` and the OpenAPI fixture pass unchanged.
- [x] 2.2 `test_boundaries.py`: (the two quality route entries were dropped in 2.1, with the routes);  add `quality` to `FEATURE_PACKAGES`; the repo rule skips a missing `repo.py`; a feature without `repo.py` may not import `psycopg` in `service.py`. Show each failure once with a deliberate bad import, including `import psycopg` in `features/quality/service.py`.

## 3. Docs

- [x] 3.1 ADR 0005 anatomy: "A feature with no SQL has no `repo.py`; file reads at a trust boundary stay in the service", and the no-`psycopg` rule for such a service. `docs/architecture/overview.md` lines 43 and 269, `docs/guides/backend-development-guide.md` line 143; grep for any other `quality.py` or `plumbline.quality` reference.
