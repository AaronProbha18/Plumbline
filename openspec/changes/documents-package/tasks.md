## 1. Repo and service

- [ ] 1.1 Rebase onto `main` after #95 (PR #118) merges; confirm `features/unanswered/` and `features/feedback/` exist and the suite passes before any change. Re-check that today's upload still checks the collection before `ingest`.
- [x] 1.2 `features/documents/repo.py`: `list_documents` and `delete_document` (moved from `ingestion.py`); SQL unchanged. `schemas.py` with no models yet. Covered by the existing Postgres-backed tests.
- [x] 1.3 `features/documents/service.py`: upload, samples, list, delete with the exact `NotFound` texts in `design.md`; no new transactions. Unit tests with fake `repo`, fake `ingest` and a fake collections service, no Postgres: the cases in `design.md`.

## 2. Wiring

- [x] 2.1 Routes call the service only (no `try`, no `HTTPException`); 201-or-200 from `created`; connectors annotated `dict[str, Any]`; remove `delete_document` from `ingestion.py`. Add the exact body to `test_samples_dir_missing_404` and `test_unknown_collection_is_404_before_ingestion`. Full suite, the OpenAPI fixture and `test_duplicate_upload_200` pass unchanged.
- [ ] 2.2 `test_boundaries.py`: drop the three documents route entries; add `("plumbline.ingestion", "#99")` and `("plumbline.connectors", "#99")` for `features/documents/service.py`; add `documents` to `FEATURE_PACKAGES`; drop the `index_samples` exemption. Fix the service prefix check to match a layer exactly or with a trailing `.`. Show each failure once with a deliberate bad import, including removing the `ingestion` entry.

## 3. Docs

- [ ] 3.1 ADR 0005: add to "Known gaps" that the pipeline inserts and the documents repo deletes `documents` and `chunks` until #99. Update `docs/architecture/overview.md` and `docs/guides/backend-development-guide.md` where they name the documents routes or `delete_document` (grep `delete_document`, `documents/routes`, `ingestion.py`).
