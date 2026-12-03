Issue: #96

Follows ADR 0005 ("Anatomy of a feature package", set by #92), migration step 5. Depends on #95 (PR #118), which depends on #94 (PR #117): this branch rebases onto `main` after #95 merges.

## Why

The documents routes run raw SQL, loop over the samples directory catching parse errors, and raise `HTTPException` themselves, so the feature's rules can only be tested against Postgres. `delete_document` sits in the ingest pipeline module although it is plain documents SQL.

## What Changes

- `features/documents/` gets the four ADR 0005 files:
  - `repo.py`: `list_documents` (frozen rows) and `delete_document` (moved from `ingestion.py`, returns whether a row went). SQL text unchanged.
  - `service.py`: upload (`NotFound("Collection not found")` checked before `ingest`, as today; then `collections_service.add_document`), samples (sorted files, `UnsupportedFileType` and `ParseError` into `failed`, `NotFound(f"samples directory not found: {directory}")` with the directory passed in), list (merged with `collections_service.of_documents`), delete (`NotFound("Document not found")`). No new transactions.
  - `routes.py`: calls the service only; no `try`, no `HTTPException`; keeps the 201-or-200 choice from `created`; the connectors dependency is annotated `dict[str, Any]`, so it no longer imports `plumbline.connectors`.
  - `schemas.py`: empty of request models today (upload is multipart); responses stay dicts until #109.
- `ingestion.py` keeps the pipeline (`ingest`, `_existing`, `new_document_id`, `UnsupportedFileType`, `IngestResult`); only `delete_document` leaves it.
- `test_boundaries.py`:
  - remove the three documents route entries (#96);
  - add `LEGACY_SERVICE_IMPORTS` entries for `features/documents/service.py`: `("plumbline.ingestion", "#99")` and `("plumbline.connectors", "#99")`;
  - add `documents` to `FEATURE_PACKAGES`;
  - drop the `index_samples` exemption from the "routes catch no mapped error" test;
  - **fix the service prefix check**: `plumbline.ingestion` passes today by matching the `plumbline.ingest` prefix; an allowed layer now matches only exactly or with a trailing `.`, so `ingestion` passes only through its legacy entry.
- Docs: ADR 0005 known gaps gain "the pipeline inserts and the documents repo deletes `documents` and `chunks` until #99"; architecture overview and backend guide references to the documents routes and `delete_document`.

## Non-Goals

- Changing behaviour, URLs, responses or SQL results; the ingest pipeline (#99); making upload plus collection-add atomic; changing the samples 404 text, which echoes a server path (#119); response models (#109); other features.

## Capabilities

### New

- none

### Modified

- none (behaviour-preserving refactor; archived with `--skip-specs`)

## Risk

| Area | Yes/No | Note |
| --- | --- | --- |
| Answer quality (retrieval, ranking, chunking, embeddings, prompts, graph) | No | `ingest()`, chunking and embedding are untouched. |
| Connector / ingestion | No | The pipeline is called unchanged; only its caller moves. |
| Auth / document ACLs | No | |
| Public API or stream contract | No | Bodies, statuses (201/200, 404, 415, 422) and the OpenAPI fixture stay identical. |
| Persistence / migration | No | Same SQL, no new transactions. |
| New external dependency or service | No | |

## Impact

`backend/src/plumbline/features/documents/{routes,service,repo,schemas}.py`, `backend/src/plumbline/ingestion.py` (`delete_document` removed); backend tests (`test_boundaries.py`, service unit tests, two exact-body assertions added); `docs/adr/0005-backend-feature-packages.md`, `docs/architecture/overview.md`, `docs/guides/backend-development-guide.md`.
