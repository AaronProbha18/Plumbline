## Context

On `main` after #95: `features/documents/routes.py` holds upload, samples, list and delete. It imports `collections_service`, `plumbline.connectors` (`FileConnector`, `ParseError`) and `plumbline.ingestion` (`UnsupportedFileType`, `delete_document`, `ingest`) under three route allowlist entries owned by #96. It runs the list SQL itself, loops over the samples directory catching `UnsupportedFileType` and `ParseError`, and raises `HTTPException(404, ...)` three times. `test_boundaries.py` exempts `index_samples` from the check that routes catch no mapped error.

## Decisions

### Pipeline through a legacy entry (triage decision 1)

- **Choice**: `service.py` imports `ingest` and `UnsupportedFileType` from `plumbline.ingestion` under `LEGACY_SERVICE_IMPORTS` `("plumbline.ingestion", "#99")`.
- **Prefix fix**: the service check accepts `m.startswith(("plumbline.core", "plumbline.answering", "plumbline.ingest"))`, so `plumbline.ingestion` passes with no entry at all. It becomes: `m == p or m.startswith(p + ".")` for each allowed layer `p`. Shown once: with the `ingestion` entry removed, the test fails naming `plumbline.ingestion`.

### `delete_document` moves to the repo (triage decision 2)

- **Choice**: `repo.delete_document(conn, public_id) -> bool` (same SQL). No test imports it from `ingestion`.

### `ParseError` (triage decision 3)

- **Choice**: `service.py` imports `ParseError` from `plumbline.connectors` under `("plumbline.connectors", "#99")`. The ADR rule stays unchanged. A note on #99 asks it to re-export `ParseError` from `ingest`, so connectors stay behind one layer and this entry goes.

### Route type hint (triage decision 4)

- **Choice**: `connectors: Annotated[dict[str, Any], Depends(get_connectors)]`; the route no longer imports `plumbline.connectors`. Dependency types are not in the OpenAPI schema.

### Errors (triage decision 5)

- **Choice**: exact texts, raised by the service: `NotFound("Collection not found")`, `NotFound(f"samples directory not found: {directory}")`, `NotFound("Document not found")`. The route passes `settings.samples_dir`.
- **Tests**: `test_documents_api.py::test_samples_dir_missing_404` and `test_collections_api.py::test_unknown_collection_is_404_before_ingestion` do not assert the exact body today (the first checks only that the path is in `detail`, the second only the status); each gains the exact body. Added assertions, not changed ones.
- **Known issue, not changed**: the samples 404 echoes a server filesystem path in its body. Tracked in #119.

### Upload status (triage decision 6)

- **Choice**: the service returns `asdict(IngestResult)`; the route sets 200 when `created` is false, else 201. Covered by `test_documents_api.py::test_duplicate_upload_200` (status 200, `created` false) and the 201 tests; no new test needed.

### Order and transactions (triage decision 7)

- **Order (checked)**: today's route calls `collections_service.exists` before `ingest`, and `test_unknown_collection_is_404_before_ingestion` pins it. The service keeps that order, so nothing is stored for an unknown collection, as today.
- **No new transactions**: `ingest` keeps its own transaction inside the pipeline; `collections_service.add_document` runs after it on autocommit. A failure in `add_document` leaves the document stored, as today.

### Boundaries (triage decision 8)

- Remove the three `features/documents/routes.py` entries; add the two service entries above; add `documents` to `FEATURE_PACKAGES`; drop `fn.name != "index_samples"` from the mapped-error test, since the `try` moves to the service.

### Unit tests (triage decision 9)

- Fake `repo`, fake `ingest`, fake collections service via `monkeypatch`; dummy connection; no Postgres. Cases:
  - unknown collection raises `NotFound("Collection not found")` and `ingest` is not called;
  - a known collection gets `add_document` after `ingest`;
  - samples: files in sorted order; `UnsupportedFileType` and `ParseError` land in `failed` with `str(exc)`; any other exception propagates; a missing directory raises with its exact text;
  - list merges collections, `[]` for a document in none;
  - delete raises `NotFound("Document not found")` when the repo deletes nothing.

## Interfaces

```python
# features/documents/service.py
def upload(conn, data: bytes, filename: str, connectors: dict, embeddings,
           collection_id: str | None = None) -> dict: ...   # NotFound
def index_samples(conn, directory: Path, connectors: dict, embeddings) -> dict: ...  # NotFound
def list_documents(conn) -> list[dict]: ...
def delete(conn, public_id: str) -> None: ...                # NotFound
```

## Data

none

## Risks / Open Questions

- Two layers write `documents` and `chunks` (the pipeline inserts, the documents repo deletes) until #99; recorded in ADR 0005's known gaps.
- `("plumbline.connectors", "#99")` assumes #99 re-exports `ParseError` from `ingest`; #99's issue does not say so yet, so a note is posted there.
