Issue: #71

## Why

Every document sits in one flat list, so a team with HR policies, product manuals and store procedures cannot group them.

## What Changes

- Tables `collections` (`col_` public id, name 1-100 characters, trimmed, unique ignoring case) and `document_collections` (membership, `ON DELETE CASCADE` on both sides). Migration `0006`, mirrored in `datamodel/models/plumbline`.
- `GET /collections` (each with its document count), `POST /collections`, `PATCH /collections/{id}` (rename), `DELETE /collections/{id}`. `PUT` / `DELETE /collections/{id}/documents/{document_id}` add or remove a document. 404 for unknown ids, 409 for a duplicate name, 422 for an invalid name; no internal details.
- `GET /documents` adds `collections: [{id, name}]` per document.
- `POST /documents` accepts an optional `collection_id` form field: the new document joins it, and so does an existing one on a duplicate upload. An unknown id returns 404 before ingestion. Sample documents arrive Unsorted.
- Documents page: a collections panel (All documents, each collection with its count, Unsorted; New, Rename, Delete with confirmation), filtering the list on the client; chips per row; collection checkboxes and "New collection" in each row's actions menu; uploads join the selected collection.
- Docs: architecture overview (tables, routes) and the frontend guide where the Documents page is described.

## Non-Goals

- Searching or chatting within a collection.
- Nested collections, per-collection permissions, automatic sorting.

## Capabilities

### New

- `document-collections`: create, rename, delete collections; membership; the panel, chips and menus on the Documents page.

### Modified

- none (the document list and upload gain fields covered by the new capability's requirements)

## Risk

| Area | Yes/No | Note |
| --- | --- | --- |
| Answer quality (retrieval, ranking, chunking, embeddings, prompts, graph) | No | Retrieval ignores collections in this change. |
| Connector / ingestion | No | Ingestion is unchanged; the upload route adds a membership row after it. |
| Auth / document ACLs | No | Collections organise, they do not restrict; no user accounts yet. |
| Public API or stream contract | Yes | New `/collections` routes; `GET /documents` gains `collections`; `POST /documents` gains `collection_id`. |
| Persistence / migration | Yes | Two new tables. |
| New external dependency or service | No | |

## Impact

`backend/migrations/versions/0006_*`, `datamodel/models/plumbline/domains/rag/tables/{collections,document_collections}.yaml`, new `backend/src/plumbline/collections.py`, `backend/src/plumbline/api/app.py`, backend tests; `frontend/src/documents/*` and a new `frontend/src/collections/`; `docs/architecture/overview.md`, the frontend guide.
