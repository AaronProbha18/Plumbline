## 1. Storage

- [x] 1.1 Datamodel toolkit: add an optional expression to `Index` in `datamodel/tools/schema.py`; `validate.py` accepts it and `ddl.py` emits a safe index name and `(<expr>)` (`drift.py` already compares `pg_get_indexdef`). Add a datamodel test for validate plus DDL of a `lower(name)` unique index.
- [x] 1.2 Alembic revision `0006` creates `collections` and `document_collections` (surrogate `id` plus a unique pair); add both tables to `datamodel/models/plumbline/domains/rag/tables/` in the same task (ADR 0004). Test upgrade, downgrade, the case-insensitive unique name, and both cascades.

## 2. API

- [x] 2.1 `collections.py` and `GET`/`POST`/`PATCH`/`DELETE /collections`: counts, name trimming and length (422), duplicate ignoring case (409), unknown id (404). Tests for each.
- [x] 2.2 `PUT`/`DELETE /collections/{id}/documents/{document_id}` (idempotent, 404 for either unknown id) and `collections` on each `GET /documents` item. Tests, including counts after a document delete.
- [x] 2.3 `POST /documents` optional `collection_id`: 404 before ingestion when unknown; the new or already-indexed document joins it. Tests for created and duplicate uploads; samples stay Unsorted.

## 3. Frontend

- [x] 3.1 `collections/api.ts` and a `useCollections` hook, plus `collections` on documents in `documents/api.ts`, with tests.
- [x] 3.2 Collections panel: All documents, collections with counts, Unsorted; selecting filters the list; current collection announced. Tests.
- [x] 3.3 New, Rename and Delete (with confirmation) in the panel, showing 409 and 422 errors inline. Tests.
- [x] 3.4 Chips on rows, and collection checkboxes plus "New collection" in each row's actions menu. Tests, including keyboard use.
- [x] 3.5 Upload with a collection selected sends `collection_id`; the list and counts refresh. Tests.

## 4. Docs

- [x] 4.1 `docs/architecture/overview.md`: the two tables and the collections routes; the frontend guide's Documents section describes the panel.
