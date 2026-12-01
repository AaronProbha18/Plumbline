## Context

`documents` holds title, filename, connector and content hash; `GET /documents` returns every document; `POST /documents` ingests a file and returns `created: false` (200) for a known content hash. Migrations run to `0005` (#61). Integer ids stay inside the backend; public ids are prefixed ULIDs from `new_public_id`.

## Decisions

### Two tables, many-to-many (triage decision)

- **Choice**: `collections` plus a `document_collections` join table, cascading from both sides. Unsorted = a document with no membership row; it is not stored.
- **Alternatives**: A `collection_id` column on `documents` (rejected: a document can be in several collections). An array column (rejected: no FK, no cascade).
- **Why**: Deleting a collection or a document cleans up membership in the database, with no app code (acceptance criteria 4 and 5).
- **ADR**: none (local to this change)

### Name rules (triage decision)

- **Choice**: Trim, 1-100 characters (`CHECK`), unique on `lower(name)` (unique index). A violation of the unique index maps to 409, a bad length to 422.

### Upload joins the selected collection (triage decision)

- **Choice**: Optional `collection_id` form field. Resolve it first (404 if unknown), ingest, then `INSERT ... ON CONFLICT DO NOTHING` the membership for the new or existing document.
- **Why**: A duplicate upload into a collection adds the existing document (issue assumption confirmed). Samples go through their own route and stay Unsorted.

### Filter on the client

- **Choice**: `GET /documents` returns each document's collections; the page filters by the selected collection or Unsorted. `GET /collections` supplies the panel counts.
- **Alternatives**: A `collection` query parameter (rejected: the page already loads every document; one more parameter for no saving).

### Membership routes

- **Choice**: `PUT` and `DELETE /collections/{id}/documents/{document_id}`, both idempotent, 204.
- **Why**: Matches the per-checkbox toggle in the row menu.

## Interfaces

```python
# GET /collections -> [{"id": "col_...", "name": "HR Policies", "document_count": 3}]  ordered by name
# POST /collections {"name": str} -> 201 {"id", "name", "document_count": 0}; 409 duplicate; 422 invalid
# PATCH /collections/{id} {"name": str} -> 200; 404; 409; 422
# DELETE /collections/{id} -> 204; 404
# PUT /collections/{id}/documents/{document_id} -> 204; 404 if either is unknown
# DELETE /collections/{id}/documents/{document_id} -> 204; 404 if either is unknown
# GET /documents items gain: "collections": [{"id": "col_...", "name": str}]
# POST /documents multipart gains optional "collection_id"
```

## Data

```sql
CREATE TABLE collections (
  id         bigserial PRIMARY KEY,
  public_id  text UNIQUE NOT NULL,
  name       text NOT NULL CHECK (char_length(name) BETWEEN 1 AND 100 AND name = btrim(name)),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX collections_name_lower ON collections (lower(name));

CREATE TABLE document_collections (
  id            bigserial PRIMARY KEY,
  document_id   bigint NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
  collection_id bigint NOT NULL REFERENCES collections(id) ON DELETE CASCADE,
  UNIQUE (document_id, collection_id)
);
CREATE INDEX document_collections_collection ON document_collections (collection_id);
```

The datamodel toolkit gains expression-index support (task 1.1); the mirror declares `collections_name_lower` through it.

Migration `0006`; mirrored in `datamodel/models/plumbline/domains/rag/tables/` (ADR 0004).

## Risks / Open Questions

- Collection names are free text typed by people; classify them with OQ-ANSWERS-001's free-text question. No separate rule.
- Resolved: the mirror has no composite primary key, so the join table uses a surrogate `id` plus a unique pair. The mirror cannot express `lower(name)`, so task 1.1 extends it.
