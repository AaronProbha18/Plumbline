# retriever-protocol Specification

## Purpose

Retrieval behind one `Retriever` protocol, and the `answering/` and `ingest/` package layout that uses it. Every retrieval call site goes through the protocol, and a move of code must not change what is retrieved, the prompt, or any endpoint. Introduced by the `answering-ingest-packages` change (issue #99).

## Requirements

### Requirement: Retrieval behind a Retriever protocol
Every caller that retrieves chunks SHALL do so through a `Retriever` (`retrieve(question, scope, top_k)`), built in its composition root; no feature service, graph or CLI code SHALL call the retrieval SQL directly.

#### Scenario: All call sites use the protocol
- **GIVEN** chat, single re-check, the re-check-all job, the starter-question sweep and the eval CLI
- **WHEN** they retrieve
- **THEN** each calls a `Retriever` built in `api/deps.py`, `api/app.py` or `evals/runner.py`, passing `top_k` explicitly

#### Scenario: Scoped and unscoped retrieval unchanged
- **GIVEN** scoped and unscoped retrieval
- **WHEN** the existing retrieval tests run against `PgVectorRetriever`
- **THEN** they pass with their assertions unchanged

#### Scenario: Empty scope means no documents
- **GIVEN** `Scope(collection_ids=())`
- **WHEN** retrieving
- **THEN** no chunks are returned, as `collection_ids=[]` does before this change; and `Scope()` searches all documents

#### Scenario: Retrieval parity
- **GIVEN** every eval question, unscoped and with one collection scope, on the same local database
- **WHEN** `scripts/retrieval_parity.py` runs on `main` and on the branch
- **THEN** chunk ids and ranks are identical, and every score is within 1e-6

### Requirement: Answering and ingest packages
The graph, prompts and retrieval types SHALL live in `answering/`, and chunking and the ingestion pipeline in `ingest/`, with no public behaviour change.

#### Scenario: Test suite
- **GIVEN** the backend test suite
- **WHEN** it runs
- **THEN** it passes, with test changes limited to import paths, how the retriever is constructed and called, and `test_boundaries.py`; assertions unchanged

#### Scenario: Endpoints unchanged
- **GIVEN** any existing endpoint
- **WHEN** called before and after this change
- **THEN** the URL, status codes, response body and stored rows are the same, and the OpenAPI, response-bytes and contract tests pass at every commit

#### Scenario: Prompt and SQL unchanged
- **GIVEN** the prompt text and retrieval SQL
- **WHEN** diffed against `main`
- **THEN** they are unchanged, and the prompt rendered for a fixed question and fixed chunks is byte-identical

#### Scenario: Graph boundary
- **GIVEN** `answering/graph.py`
- **WHEN** `test_boundaries.py` runs
- **THEN** it imports no `fastapi`, `psycopg` or `infra`

#### Scenario: Connectors behind ingest
- **GIVEN** `features/documents/service.py`
- **WHEN** `test_boundaries.py` runs
- **THEN** it imports `ParseError` from `ingest`, not `connectors`, and no `#99` legacy entries remain

#### Scenario: Eval
- **GIVEN** the full eval with the baseline models and threshold 0.3, after both parity checks pass
- **WHEN** it runs
- **THEN** every metric is within its per-metric tolerance from `eval-plan.md`, with results in `verification.md`
