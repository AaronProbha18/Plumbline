## 1. Prerequisite

- [x] 1.1 Response-models issue #109 is open (opened at triage); link it from this PR's description, and record it in ADR 0005 as a temporary exception to "routes return schemas" for response bodies.

## 2. Repo and service

- [x] 2.1 `features/collections/repo.py`: today's SQL, one function per query, dataclass rows, `DuplicateKey` raised only for `collections_name_lower` violations. Covered by the existing Postgres-backed tests plus one asserting an unrelated unique violation is not translated.
- [x] 2.2 `features/collections/service.py`: name rules, `InvalidName` / `DuplicateName` (same bases and default message), `NotFound` with "Collection not found" and "Not found", `resolve_scope`, `of_documents`, `exists`. Unit tests with a fake `repo` module and no Postgres.

## 3. Wiring

- [x] 3.1 Routes call the service only (no `HTTPException`), `api/deps.py` and `features/documents/routes.py` use the service, `plumbline/collections.py` is deleted, tests switch imports. Full suite and the OpenAPI fixture pass unchanged; API tests assert both 404 body texts.
- [x] 3.2 `test_boundaries.py`: drop the #92 allowlist entry, rename the documents entry to `features.collections.service` (#96), and enforce ADR 0005's per-file rules for `features/collections/` and that no other feature imports its `repo.py`. Show each failure once with a deliberate bad import.

## 4. Docs

- [x] 4.1 ADR 0005 "Anatomy of a feature package" (file responsibilities, `DuplicateKey` translation with the constraint-name check, module-swap tests, autocommit note) and the architecture overview's module table.
