Issue: #200

The frontend tasks depend on #212 (the mismatch toast and the toast hook). The backend tasks don't.

## Why

After the embedding model changes, the only fixes are manual: switch back, or delete and re-upload every document. A job that re-embeds documents in place, using the chunk text Plumbline already stores, removes that.

## What Changes

- A new job kind, `re_embed`, on the existing runner. It re-embeds every document whose `embedding_model` differs from the configured model. Each document is one transaction: update its chunks' vectors in place (keeping chunk ids, so starter questions survive), then set `documents.embedding_model`.
- An Alembic revision widens `jobs.kind`'s `CHECK` to add `re_embed`, and the same task updates `datamodel/.../jobs.yaml` (ADR 0004).
- Before it starts, the job checks that the configured model's vectors fit the `chunks.embedding` column. If they don't, it refuses with a clear message and changes nothing. A different dimension needs a migration (ADR 0002) and is a separate issue.
- Retrieval searches only chunks of documents whose `embedding_model` matches the configured model, so mixed vectors are never compared with a query.
- The status endpoint reports how many documents are not yet on the configured model. The mismatch notice says, for example, "2 documents are still being re-embedded" while a run is in progress.
- Frontend (after #212): "Re-embed documents" as the mismatch toast's action and in the sidebar marker's details panel. Progress shows inline ("Re-embedding 3 of 12"), and the result is a toast, as with Re-check all.

## Non-Goals

- Changing the vector dimension (needs a migration).
- Changing chunking, ranking or the retrieval algorithm.
- Re-parsing source files (they aren't stored; chunk text is enough).

## Capabilities

### New

- `re-embedding`: the job, its dimension check, its progress and result.

### Modified

- `embedding-model-tracking`: status counts documents not on the configured model, and retrieval skips them.

## Risk

| Area | Yes/No | Note |
| --- | --- | --- |
| Answer quality (retrieval, ranking, chunking, embeddings, prompts, graph) | Yes | Every vector is regenerated, and retrieval now filters by model. |
| Connector / ingestion | No | Uses stored chunk text; the connectors are untouched. |
| Auth / document ACLs | No | |
| Public API or stream contract | Yes | A new job submit route and new fields on the embeddings status. |
| Persistence / migration | Yes | A `CHECK` constraint revision on `jobs.kind`; vectors rewritten in place. |
| New external dependency or service | No | |

## Impact

- Backend: `infra/pgvector.py`, `infra/jobs.py` handlers in `api/app.py`, `features/documents/` (job, status), a new migration, `datamodel/.../jobs.yaml`, OpenAPI fixture.
- Frontend: the mismatch toast and the sidebar marker's details panel.
- Evals: a re-embedded-corpus run and a mid-run run.
- Docs: `docs/run/` page on switching embedding models, and the overview.
