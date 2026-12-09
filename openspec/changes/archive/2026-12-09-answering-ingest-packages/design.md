## Context

Call sites today, all through `retrieve(conn, embeddings, question, top_k, collection_ids)`:

| Caller | Built in |
| --- | --- |
| Chat (`features/chat/routes.py` → graph `search=`) | `api/deps.py` `get_retriever` / `make_retriever` |
| Unanswered re-check (route) | `api/deps.py` |
| Unanswered re-check-all job | `api/app.py` `_recheck_all_handler` |
| Starter-question sweep job (#144/#156) | `api/app.py` `_starter_questions_handler` |
| Eval CLI | `evals/runner.py` (lambda over `retrieve`) |

## Decisions

1. **`Scope` and `RetrievedChunk` live in `core/retrieval.py`.** `Retriever` (in `core/protocols.py`) returns `RetrievedChunk` and takes a `Scope`, and ADR 0005 lets `core` import nothing else and `infra` import only `core`, so both types sit in `core`; `answering/retrieval.py` keeps `DEFAULT_TOP_K` and `retrieve()` until it is deleted. The graph takes `scope` as a required `State` input, with no default: a default would silently search all documents when a caller forgot it. The starter-question sweep and the re-check jobs pass `Scope()` explicitly.
2. **`Scope` preserves today's semantics.** `collection_ids=[]` today renders `collection_id = ANY('{}')`, which matches nothing: no documents. `Scope(collection_ids=())` does the same; `Scope()` / `None` means all documents. A test pins both.
3. **`Retriever.retrieve(question, scope, top_k)`**, sync. `PgVectorRetriever(conn, embeddings)` is built per connection in each composition root; the graph and feature services receive a `Retriever` and never see `conn` or SQL. `top_k` is required; callers pass `DEFAULT_TOP_K` (it lives in `answering/retrieval.py`).
4. **No shims.** Each move deletes the old module and updates every importer in the same commit.
5. **Each task's commit keeps `test_boundaries.py`, `test_openapi_contract.py`, `test_response_bytes.py` and `test_contract.py` green**, which shows nothing public changed.
6. **Parity before the eval.** A pure refactor must retrieve identically, so:
   - *Retrieval parity:* `scripts/retrieval_parity.py` runs every eval question unscoped and with one collection scope, writes JSON lines (question, scope, rank, chunk id, score) to a gitignored `.parity/`, against a local database. Dump before any move, then on the branch, and compare: chunk ids and ranks must match exactly, scores within 1e-6 (bit-identical floats can differ on harmless changes such as summation order). The script is committed; the dumps never are.
   - *Prompt parity:* a test renders the prompt for a fixed question and fixed chunks and compares it to bytes captured from `main` (a fixture file).
   - *Then one eval run on the M1*, per-metric tolerance from #26's two runs, floor 0.01 (see `eval-plan.md`). If both parity checks pass and the eval misses, re-measure `main` before suspecting the change.
7. **Parity script embeds with `models.embeddings(settings)`**, as `evals/runner.py` does, not `get_embeddings(Settings.from_env())`: that is a FastAPI dependency returning a lazy wrapper, and a script has no use for it. Each dump's first line records the embedding model id and its Ollama digest, and `--compare` refuses two dumps whose header differs, so a model change cannot pass as a retrieval change.

## Risks

- Import churn across ~20 files; mitigated by moving one package per task with the full suite green each time.
