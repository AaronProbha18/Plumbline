Issue: #99

Depends on #92–#98 (feature packages), #72 (collection scope) and #26 (run-to-run spread), all merged. Migration step 6 of "Plumbline Backend LLD: Package Structure for Scale".

## Why

`retrieve()` hard-codes one search shape, and the graph, prompts, retrieval, chunking and ingestion sit side by side at the package root. Hybrid search or reranking would each mean a new branch inside one function.

## What Changes

- **`answering/`**: `graph.py`; `prompts.py` (`PROMPT`, the retry prompts, `NOT_IN_SOURCES`, `ABSTAIN_MESSAGE`, moved out of `graph.py`); `retrieval.py` (`DEFAULT_TOP_K`, and `retrieve()` until the protocol replaces it).
- **`ingest/`**: `chunking.py`, `pipeline.py` (today's `ingestion.py`), and a re-export of `ParseError`. `features/documents/service.py` imports `ParseError` from `ingest`, not `connectors`.
- **`core/retrieval.py`**: `RetrievedChunk` (moved from `answering/retrieval.py`: `Retriever` returns it and `core` imports nothing above it) and `Scope` (frozen; `collection_ids: tuple[int, ...] | None`; `None` = all documents, `()` = no documents, as `[]` does today). **`core/protocols.py`**: `Retriever` with `retrieve(question, scope, top_k) -> list[RetrievedChunk]`, sync like today.
- **`infra/pgvector.py`**: `PgVectorRetriever(conn, embeddings)`, today's SQL unchanged, scope applied in SQL before ranking.
- **Every call site goes through a `Retriever`**, built in its composition root: chat and single re-check (`api/deps.py`), the re-check-all and starter-question jobs (`api/app.py`), and the eval CLI (`evals/runner.py`). Callers pass `DEFAULT_TOP_K`; the protocol has no default.
- The old root modules (`graph.py`, `retrieval.py`, `chunking.py`, `ingestion.py`) are deleted in the task that moves them; no shims. The `#99` entries in `test_boundaries.py` go.
- `scripts/retrieval_parity.py`: dumps chunk ids, ranks and scores for every eval question, scoped and unscoped, to a gitignored `.parity/`, and compares two dumps (ids and ranks exact, scores within 1e-6).
- `docs/architecture/overview.md` shows the new layout.

## Impact

- Backend: the moved modules, their importers (about 20 files including tests), `core/retrieval.py`, `core/protocols.py`, `infra/pgvector.py`, `api/app.py`, `api/deps.py`, `evals/runner.py`.
- No change to prompt text, top-k, threshold, SQL, endpoints, responses or stored rows. No database change.
- Answer quality: labelled, because the answer path moves; the parity checks and one eval run show it unchanged.
