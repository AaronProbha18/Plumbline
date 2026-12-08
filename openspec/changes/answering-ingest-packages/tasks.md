Every task's commit leaves the full backend suite green, including `test_boundaries.py`, `test_openapi_contract.py`, `test_response_bytes.py` and `test_contract.py`. No shims: each move deletes the old module and updates every importer.

## 1. Baselines on main (before any move)

- [x] 1.1 `scripts/retrieval_parity.py`: for every eval question, unscoped and with one collection scope, write JSON lines (question, scope, rank, chunk id, score) through today's `retrieve` to a gitignored `.parity/` (added to `.gitignore` here); a `--compare A B` mode passes when chunk ids and ranks match exactly and every score is within 1e-6. Docstring: how to run it on `main` and on the branch. Add a prompt-parity test: render `PROMPT` for a fixed question and fixed chunks and compare to a fixture captured now. Add a test that `collection_ids=[]` returns no chunks. Run the script on this pre-move tree; the dump stays in `.parity/` and is never committed. Test: the new tests pass on `main`.

## 2. Packages

- [x] 2.1 `answering/`: move `graph.py`; move `PROMPT`, the retry prompts, `NOT_IN_SOURCES` and `ABSTAIN_MESSAGE` to `answering/prompts.py`; move `RetrievedChunk` and `DEFAULT_TOP_K` to `answering/retrieval.py`, leaving `retrieve()` there for now. Update importers; drop the `plumbline.graph` `#99` entries. Test: suite, and the prompt-parity test unchanged.
- [x] 2.2 `ingest/`: move `chunking.py` and `ingestion.py` (as `pipeline.py`); re-export `ParseError` from `ingest`; point `features/documents/service.py` at it. Drop the `plumbline.ingestion` and `plumbline.connectors` `#99` entries. Test: suite.

## 3. Retriever

- [ ] 3.1 First move `RetrievedChunk` to `core/retrieval.py` (own commit; `Retriever` returns it and `core` imports nothing above it). `core/retrieval.py`: `Scope`; `core/protocols.py`: `Retriever`; `Scope` is a required graph `State` input, and the sweep and re-check jobs pass `Scope()` explicitly; `infra/pgvector.py`: `PgVectorRetriever(conn, embeddings)` with today's SQL; `Scope(collection_ids=())` returns nothing. Route every call site through it: `api/deps.py` (chat, single re-check), `api/app.py` (re-check-all and starter-question jobs, built inside each handler on that job's own pool connection), `evals/runner.py`. Callers pass `DEFAULT_TOP_K`. Delete `retrieve()`. Point the retrieval tests and the empty-scope test at `PgVectorRetriever` (construction and call only). `test_boundaries.py`: `answering/graph.py` imports no `fastapi`, `psycopg` or `infra`. Test: suite; retrieval parity script (switched to `PgVectorRetriever`) `--compare` against the task 1.1 dump passes; the command and its output go in `verification.md`.

## 4. Docs

- [ ] 4.1 `docs/architecture/overview.md`: the `answering/`, `ingest/`, `Retriever` and `infra/pgvector.py` layout. Test: `mkdocs build --strict`, `check_links.py`.

## 5. Eval

- [ ] 5.1 On the reference M1 with the baseline models and threshold 0.3: one full `plumbline-eval`. Record both parity results and the per-metric comparison in `verification.md`. Test: the pass rule in `eval-plan.md`.
