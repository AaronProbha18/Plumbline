# Backend development guide

Rules for writing backend code in Plumbline, for people and AI agents
alike. Every rule describes how the code already works; where a rule is
enforced by a test, the test is named. For the system's shape, read
[the architecture overview](../architecture/overview.md) first. For coding
style in general, follow the guidelines in [CLAUDE.md](https://github.com/AaronProbha18/Plumbline/blob/main/CLAUDE.md):
think first, keep it simple, make surgical changes, and verify.

## Contents

1. [Code organisation](#1-code-organisation)
2. [API conventions](#2-api-conventions)
3. [Errors](#3-errors)
4. [Ingestion invariants](#4-ingestion-invariants)
5. [Answer graph and prompts](#5-answer-graph-and-prompts)
6. [Models](#6-models)
7. [Database and migrations](#7-database-and-migrations)
8. [Testing](#8-testing)
9. [Style](#9-style)
10. [Quick reference](#10-quick-reference)

## 1. Code organisation

The target layering is in [ADR 0005](../adr/0005-backend-feature-packages.md).

**1.1 Routes are thin.** A route validates input, calls one module, and
lets that module's errors propagate; `api/errors.py` maps them to status codes.
Logic lives in `ingest/pipeline.py`, `answering/retrieval.py`, `answering/graph.py` and so on, where it
can be tested without HTTP.

```python
# ✅ features/documents/routes.py: the route calls the service; no try/except for mapped errors
    service.delete(conn, document_id)
```

To add a route: put it in `features/<name>/routes.py` on that file's
`router`, import providers from `api/deps.py`, and (for a new feature)
include the router in `create_app()` in `api/app.py`. A routes file imports
only `fastapi`, its own `service` and `schemas`, and `api.deps`; a flat
module not yet behind a service goes in `LEGACY_ROUTE_IMPORTS` in
`tests/test_boundaries.py` with the `#<issue>` that removes it. A service's own
flat-module import goes in `LEGACY_SERVICE_IMPORTS` the same way, and
`service.py` may import only its own repo, other features' services,
`answering`, `ingest`, `core` and `psycopg`. A stale entry fails the test. Keep the
OpenAPI fixture (`tests/fixtures/openapi.json`) in step when the contract
changes on purpose.

**1.2 Composition roots.** Only `api/app.py`, `evals/runner.py` and a
feature's `cli.py` (a command's entry point) wire together the database,
models, connectors and graph. Every other module receives what it needs as arguments.

**1.3 Inject dependencies; don't import them.** The graph gets a `Retriever`
(`retrieve(question, scope, top_k)`) and an LLM, so its tests need no database and no model:

```python
# ✅ api/deps.py
def get_retriever(conn: Conn, embeddings: Annotated[object, Depends(get_embeddings)]):
    return PgVectorRetriever(conn, embeddings)
```

```python
# ❌ answering/graph.py reaching for infrastructure
import psycopg
```

*Enforced by* `tests/test_boundaries.py`.

**1.4 One environment reader.** Environment variables are read only in
`core/settings.py` (`Settings.from_env()`). Routes take `Cfg` from
`api/deps.py`; the eval runner builds `Settings` once. Error messages name a
variable, never its value. The variables and what fails when are listed in
the Settings table of `docs/architecture/overview.md`. The vector dimension
(`PLUMBLINE_EMBEDDING_DIM`) is the one read outside it, in migration `0001`.
*Enforced by* `tests/test_boundaries.py`.

**1.5 Sync routes, connections from a pool.** Routes are plain `def`,
so FastAPI runs them in a threadpool, and `get_conn` borrows one psycopg
connection per request from a `psycopg_pool` pool, waiting at most 5
seconds. The app's lifespan opens the pool (`infra/db.py`, `app.state.pool`)
and closes it on shutdown; it opens without waiting, so the app starts while
Postgres is down. Connections are autocommit and checked before they are
handed out. The pool is per process: N workers hold up to N x
`PLUMBLINE_DB_POOL_MAX` Postgres connections (default 5 each). A test that
needs the database either overrides `get_conn` or runs the lifespan with
`with TestClient(app)`.

**1.6 Long work is a job.** Work that outlasts a request runs through the
`JobRunner` protocol (`core/protocols.py`), never in a route: a service calls
`runner.submit(kind, payload)` and returns the job id at once, and the route
gets the runner from `api/deps.get_job_runner`. `infra/jobs.InProcessJobRunner`
runs one job at a time on a worker thread with its own pool connection, one
active job per kind (a partial unique index on `jobs`), and a handler
`(conn, payload, progress) -> result` registered in `create_app()`. A failed
job's `error` is fixed text; the exception goes to the log. A feature never
imports `infra`, except its `cli.py`, a composition root (`tests/test_boundaries.py`). Startup fails every active job,
and `submit` fails an active row left by another process (`jobs.runner_id`),
so jobs assume a single API process. When a job becomes `succeeded` or `failed` (`_finish`, the stale-runner path in `submit`, `recover_interrupted`), `prune_finished` keeps only the 20 newest finished rows of its kind in the same transaction; queued and running rows are never pruned. A handler must call `progress()`
regularly: shutdown stops a job only at its next `progress()` call, so a
handler that never calls it cannot be stopped. To add a kind: add it to the `jobs.kind`
`CHECK` in a migration and the data model, write the handler, and register it
in `create_app()`.

## 2. API conventions

**2.1 Status codes mean one thing each.**

| Code | When |
| --- | --- |
| 201 | a new document was indexed |
| 200 | the same bytes were already indexed (`created: false`), so uploads are idempotent |
| 204 | `DELETE /documents/{document_id}` removed the document and its chunks |
| 404 | `DELETE /documents/{document_id}` for an unknown or already-deleted id; the message is always "Document not found" |
| 204 | (also) `POST /feedback` stored the rating, or replaced the earlier one for that answer |
| 404 | (also) `POST /feedback` for an unknown `answer_id`; the message is always "Answer not found" |
| 200 | `GET /conversations` (newest first, `[]` when empty) and `GET /conversations/{conversation_id}` (with the chat's `scope` and each turn's, null for All documents); `PATCH /conversations/{conversation_id}` returns the stored title and `updated_at` |
| 204 | (also) `DELETE /conversations/{conversation_id}`; the answers and their feedback stay |
| 404 | (also) an unknown `conversation_id` on any `/conversations/{conversation_id}` route, or in a `POST /chat` request (checked before anything is generated); the message is always "Conversation not found" |
| 200 | (also) `GET /unanswered`: refused and thumbs-down questions grouped by question; `days` of 7, 30 or 90 limits the range, absent means all time; each group has an opaque `id`, and `dismissed=true` lists only dismissed groups (default `false` hides them); the response is `{items, counts}` with `counts: {open, dismissed}` for the same range, and each item has `dismissed_at` and `count_since_dismissed` (null and 0 when open); `items` holds at most the 100 newest groups while `counts` stays the full total |
| 422 | (also) `GET /unanswered` with a `days` other than 7, 30 or 90 |
| 204 | (also) `POST /unanswered/{id}/dismiss` hid the group; answers and feedback are unchanged |
| 204 | (also) `POST /unanswered/{id}/restore` showed it again with its full count; 404 "Not found" for an unknown id |
| 404 | (also) `POST /unanswered/{id}/dismiss` for an unknown id; the message is always "Not found" |
| 200 | (also) `POST /unanswered/{id}/recheck`: `{resolved, document_title?}`; it records no answer, conversation or turn. 404 "Not found" for an unknown or dismissed id, 503 "Re-check failed" when the pipeline fails (nothing written). A re-check holds the local model for its whole run, so chat requests wait behind it |
| 202 | (also) `POST /unanswered/recheck-all` with `{"days": 7 \| 30 \| 90 \| null}` started a job: `{job_id}`; 200 with the running job's id when one is already active; 422 for another `days` |
| 200 | (also) `GET /jobs/{job_id}`: `{id, kind, state, done, total, result, error, created_at, started_at, finished_at}`; 404 "Job not found" for an unknown id; a failed job's `error` is `job failed` or `interrupted by restart` |
| 200 | (also) `GET /starter-questions`: `{questions: [{question, document_id, document_title}]}`, at most three from different documents, newest documents first, one random question each per call; repeatable `scope` (`col_` ids, none is all documents; unknown ids are dropped, so only unknown ones give `{"questions":[]}`); public ids only |
| 200 | (also) `POST /data/delete-everything` with JSON `{"confirm": "delete everything", "include_documents": false}`: deletes chats, answers, feedback, unanswered questions and finished jobs (and documents with what they own when `include_documents`) in one transaction; `{conversations, answers, feedback, unanswered_questions, jobs, documents}`, counts only. 422 and nothing deleted for any other `confirm`, a missing body or field, or a body that is not `Content-Type: application/json` |
| 422 | (also) `POST /unanswered/{id}/dismiss` on a Marked wrong group without a `reason` of `fixed`, `not_a_problem` or `other`, or with a `note` over 500 characters |
| 200 | `GET /quality` always; no usable summary is `state: "not_measured"`, never an error |
| 200 | (also) `GET /connectors` always; a connector that failed to load or declares another contract version is not listed |
| 404 | (also) `POST /documents/samples` when the samples directory is missing; the body is fixed text and the path is logged |
| 409 | (also) `POST /documents` and `POST /documents/samples` when a stored document was indexed with another embedding model than `PLUMBLINE_EMBEDDINGS`; body `{"detail", "code": "embedding_model_mismatch"}`, refused before parsing, embedding or any write |
| 200 | (also) `GET /models/embeddings/status`: `{status: "ok" \| "mismatch", configured, indexed, unrecorded}`, a database query only, no model call |
| 415 | no connector handles the file type; the message lists the supported types |
| 422 | the connector can't read the file (`ParseError`), or the request body is invalid (for `/feedback`: unknown rating or reason, a reason on thumbs up, a comment over 2000 characters; for `PATCH /conversations/{id}`: a title that is empty or over 200 characters after trimming, or a missing `title`) |
| 500 | anything else; the client never sees internal details |

**2.2 Public ids only.** Clients see `document_id` (`doc_<ULID>`),
`answer_id` (`ans_<ULID>`) and `conversation_id` (`conv_<ULID>`). Internal integer ids, `RetrievedChunk.chunk_id`
and a source file's `filename` (kept on the recorded answer for the
feedback export) never leave the backend: `/chat` strips `filename` from the
`citations` event.

**2.3 No confidence numbers.** Responses never carry a model-reported
confidence or a retrieval score. Trust comes from citations and evals.
*Enforced by* `test_no_confidence_field_anywhere` in `tests/test_chat_api.py`.

**2.4 `/chat` is a contract.** Its SSE events (`delta`, `citations`,
`abstain`, `scope_empty`, `error`, `done`) are fixed in design D8, and
`frontend/src/chat/adapter.ts` consumes them. Changing one means changing
the other **in the same PR**. The request may carry `conversation_id`
(`conv_<ULID>`): an unknown one is a 404 before the graph runs. It may also carry
`scope`, a list of `col_` ids (`null` or `[]` is All documents):
`features/collections/service.py` `resolve_scope` drops unknown ids, retrieval filters in SQL to
the documents in those collections, and the resolved `[{id, name}]` is
recorded on the answer and the conversation. A scope whose collections hold
no documents gets `scope_empty` then `done` with a null `answer_id`, no graph
run and nothing recorded. `done`
carries `{"answer_id": "ans_<ULID>", "conversation_id": "conv_<ULID>"}`
for answers and abstentions, and is absent on the error path. An answer is
recorded before it streams, by the `Recorder` (`features/conversations/service.py`)
that `get_recorder` returns:
in one transaction it creates the conversation when the request named none,
inserts the answer (`features.feedback.service.record_answer`) and touches the
conversation. If recording fails the client gets `error`, never an answer it cannot
rate, and no conversation is created. `/chat` still answers only the last
message; a conversation groups answers and does not give the model history.

**2.5 `/quality` is an allowlist.** `load_quality` in
`features/quality/service.py` reads the eval runner's summary file (`PLUMBLINE_EVAL_SUMMARY`, default
`evals/reports/latest.summary.json`) and builds the response from named
fields only: the three gated metrics, PASS/FAIL and `failed` as the runner
wrote them, the run date, model ids, threshold and a `config_matches` check
of chat model, embedding model and threshold. `host`, `git_commit`, `report`,
`reason`, latency and every other summary field are never returned. A missing,
malformed, sampled or exit-2 summary is `not_measured`. Each connector entry
also carries `answerable_questions` and `unanswerable_questions` when the
summary has both as non-negative integers (both or neither, and never a
reason for `not_measured`): the runner writes them, and a summary from
before that has none. *Enforced by* `test_no_internal_fields_leak` in
`tests/test_quality.py` and `tests/test_quality_api.py`, and by
`tests/test_runner.py` for the runner's side.

**2.6 `/connectors` is an allowlist.** The route lists the registry that
`get_connectors` returns, sorted by name, and builds each entry from four
named fields: `name`, `extensions`, `contract_version` and `builtin`, which is
true when the connector class's module is under
`plumbline.connectors.builtin` (so `pdf` and `docx` are, a third-party
connector is not). Module paths, entry-point names and every other
attribute stay out. A connector the
registry skipped (it failed to load, or declares another contract version)
is not listed. The names equal the keys of `/quality`, which the Connectors
page uses to join the two. *Enforced by* `tests/test_connectors_api.py`.

**2.7 `/documents/samples` indexes the shipped samples.** `POST` with no body
runs `ingest()` on every file directly in `PLUMBLINE_SAMPLES_DIR` (the Docker
image sets `/app/samples`, which holds the four PDFs from
`evals/connectors/pdf/corpus`; unset in local dev, it defaults to that repo
folder). The response is `{"indexed": [...], "failed": [...]}`: each `indexed`
item is the upload response plus `filename`, each `failed` item is
`{"filename", "reason"}`. It is 200 even when some files fail, so callers must
read `failed`; only `ParseError` and `UnsupportedFileType` land there (an `EmbeddingModelMismatch` is not one of them: the whole call is **409**), and
anything else is a 500 as for upload. A missing directory is a 404 with fixed
text (the path is logged, not returned). A `failed` reason is the connector's
fixed message, or `file could not be parsed` if it contains a path or traceback.
Calling it again adds nothing (`created: false`), because ingestion dedupes on
the content hash. *Enforced by* the `test_samples_*` tests in
`tests/test_documents_api.py`. Like `POST /documents`, it queues one
`starter_questions` job (§1.6) when a file created a document, after the ingest
commits, and never waits for it; a duplicate or failed file queues nothing, and
a failed submit is logged, not returned.

**2.8 Every JSON route declares a response model.** The route sets
`response_model=<model>` (from its feature's `schemas.py`) and
`response_model_exclude_unset=True`; the service still returns a dict. Routes
that return 204 and the `/chat` stream have no JSON body and are exempt. The
`-> dict` annotation can stay: an explicit `response_model` wins.

- **Field order is the order sent.** Declare fields in the service dict's key order.
- **A key the service may leave out** is `T | None = None`. With
  `exclude_unset` an absent key stays absent and a real `None` stays `null`.
  A key that is always there but may be `null` is `T | None` with no default.
- **Numbers.** `int | float` where a value may be either (a bare `float` turns
  `1` into `1.0`); `int` for counts.
- **Timestamps.** Every timestamp is a `datetime` field: Pydantic writes a UTC
  value with `Z`. Do not format one with `.isoformat()` in a service; that
  writes `+00:00`.
- **A model drops a key it does not declare, silently.** When a service adds a
  key, add it to the model too.
- **A closed set is a `Literal`, defined once.** A field whose values are a
  fixed set (a state, a result, a reason) is typed with that set, so OpenAPI lists
  its values. The set lives in its feature's `schemas.py`, or in `core/vocab.py`
  when more than one feature uses it. Never copy it, and never leave the field a
  bare `str`. A set closed by a database CHECK equals that CHECK, and a set closed
  in code contains every value its producer returns.

*Enforced by* `tests/test_response_bytes.py` (each route's body equals what the
service's dict serializes to, for every shape variant), and by
`tests/test_openapi_contract.py` (every JSON success response names a model;
paths, parameters and status codes are unchanged), and for closed sets by
`tests/test_closed_sets.py` (CHECK and producer values, one definition).

## 3. Errors

**3.1 Domain exceptions, mapped at the edge.** Modules raise
`UnsupportedFileType`, `ParseError` or `JudgeNotValidated`. Services raise;
routes do not catch them. `api/errors.py` holds the one table from error base
(`InvalidInput` 422, `Conflict` 409, `Unsupported` 415, `NotFound` 404,
`ParseError` 422) to status code, and the eval CLI turns its errors into exit codes.
Request errors subclass a base from `plumbline.core.errors` (`InvalidInput`,
`Conflict`, `NotFound`, `Unsupported`; all derive from `PlumblineError`).

Some errors carry a stable `code`: branch on it, not on `detail`. A subclass sets the class attribute
`code` (a value of `core/vocab.ErrorCode`, a closed set); `api/errors.py` adds `"code"` to the body
only for errors that have one, so every other body stays `{"detail"}`. Today only
`EmbeddingModelMismatch(Conflict)` has one. *Enforced by* `tests/test_core_errors.py` and
`tests/test_closed_sets.py`.

**3.2 A broad `except` belongs only at a trust boundary**, where it turns
an unknown failure into a contract outcome:

```python
# ✅ connectors/builtin/pdf.py: a malformed upload becomes a 422, never a 500
        except Exception as exc:  # any malformed upload is a ParseError, never a 500
            raise ParseError("unreadable PDF") from exc
```

```python
# ❌ swallowing errors inside business logic
try:
    vectors = embeddings.embed_documents(texts)
except Exception:
    vectors = []
```

**3.3 Log details; send generic messages.** The chat service logs the
exception and sends the client only a fixed message:

```python
# ✅ features/chat/service.py
    except Exception:
        log.exception("answer generation failed")
        return [("error", {"message": "answer generation failed"})]
```

## 4. Ingestion invariants

These are the guarantees behind "never serve a half-indexed document".
Don't break them without an eval-backed reason and a design note.

| Invariant | Where | Proven by |
| --- | --- | --- |
| Identical bytes are stored once (SHA-256 key) | `ingest.pipeline.ingest` | `test_same_bytes_twice_is_idempotent` |
| Embed **before** any write | `ingest.pipeline.ingest` | `test_embedding_failure_stores_nothing` |
| Document + chunks in **one transaction** | `ingest.pipeline.ingest` | `test_insert_failure_rolls_back` |
| A chunk never crosses a section, so it keeps an exact locator | `ingest.chunking.chunk` | `test_never_crosses_sections` |

```python
# ✅ ingest/pipeline.py
    # Embed before any write: a provider failure must leave nothing stored.
    vectors = embeddings.embed_documents([c.text for c in chunks])
```

## 5. Answer graph and prompts

**5.1 An answer counts only with valid citations.**

```python
# ✅ answering/graph.py
        # An answer that says it cannot answer, or cites nothing, cannot be trusted.
        if NOT_IN_SOURCES in answer or not cited:
```

**5.2 Three ways to abstain:** an empty index, a best score below the
threshold (the LLM isn't called), or a model reply that is
`NOT_IN_SOURCES`, or still uncited or citation-only after one corrective
retry (`answering.graph._classify`). An abstention carries no citations.

**5.3 Prompt and threshold changes are answer-quality changes.** Editing
`PROMPT`, `DEFAULT_THRESHOLD`, `top_k` or chunk sizes changes behaviour.
Run `plumbline-eval`, compare with the baseline, and record the result
(AGENTS.md workflow rule 4). Tuning stops at the eval plan's pass rule:
change parameters, never golden answers.

**5.4 Stream only verified text.** `/chat` runs the graph to completion
before streaming (D8, option A), so an answer later withdrawn is never
shown.

## 6. Models

**6.1 Models come from `provider:model` strings** in `PLUMBLINE_LLM`,
`PLUMBLINE_EMBEDDINGS` and `PLUMBLINE_JUDGE_LLM`, called through LiteLLM;
`infra/models.py` is the only module that imports `litellm`. Never import a
provider SDK directly. Chat and judge calls set `temperature` and the context
length explicitly (a library upgrade must not change them).

**6.2 A new provider is a new entry in the `PROVIDERS` table** in
`infra/models.py`: its LiteLLM prefix per call kind, provider-specific
parameters, required environment variable names and default `api_base`. Add a
unit test for its id translation, and update the settings docs. The adapter
never branches on a provider name (a test checks the ordinary case; REVIEW.md
covers the rest). A provider outside the table is rejected at startup.

**6.3 The judge is separate on purpose.** Changing the chat model must not
silently change the judge that grades it.

**6.4 Remote endpoints use `PLUMBLINE_MODEL_BASE_URL`**, forwarded as
`api_base`, falling back to the provider's default from the table:

```python
# ✅ infra/models.py
def _api_base(entry: Provider, settings: Settings) -> str:
    return settings.model_base_url or entry.default_api_base
```

**6.5 New releases wait 7 days.** `[tool.uv] exclude-newer = "7 days"` in
`backend/pyproject.toml` keeps `uv lock` from picking a release younger than a
week (the lock records the span). To take a newer release sooner, say why in
the PR and pass `--exclude-newer <timestamp>` to `uv lock --upgrade-package
<name>`, then check the lock diff still records the 7-day span (UNVERIFIED:
confirm this on the uv version in use). To bump a package normally, run
`uv lock --upgrade-package <name>` and review the diff. CI also fails if the full `litellm` package (any version) or
`litellm-core` 1.82.7, 1.82.8 or 1.107.0 resolves in `uv.lock`
(`scripts/check_lock_denylist.py`); add a version to its `BAD_CORE` set to block
another compromised release.

## 7. Database and migrations

**7.1 Schema changes are new Alembic revisions** in `migrations/versions/`,
written as plain SQL through `op.execute`. There are no ORM models and no
autogenerate.

**7.2 Never edit a revision that has been applied anywhere.** Add a new
one.

**7.3 The vector dimension is fixed at migration time** from
`PLUMBLINE_EMBEDDING_DIM`, with no default. A different embedding model
means a new migration and re-ingestion (ADR 0002).

**7.4 One default database location:** `core/settings.py`
(`Settings.from_env().database_url` returns it). Don't hard-code a URL anywhere else.

**7.5 A new revision also updates `datamodel/models/plumbline/`** in the
same PR. The `plumbline-drift` CI job applies Alembic head and the generated
YAML schema to two databases and fails when they differ (ADR 0004).

**7.6 Vector search has no index until about 50k chunks.**
`PgVectorRetriever` (`infra/pgvector.py`) scans every chunk exactly. In the
data-model spike (Postgres 16, pgvector 0.6, 2-core machine, synthetic
768-dim chunks; indicative, not re-run), a query took about 50 ms at 20k
chunks (98 MB) and about 370 ms at 100k chunks (488 MB). That is small next
to answer generation. Revisit the threshold with real numbers. Before adding
an index:

1. **Drop the tiebreak.** An HNSW index can't serve
   `ORDER BY c.embedding <=> %s::vector, c.id`. Verified with `EXPLAIN` on
   pgvector 0.6 in the data-model spike: with the tiebreak, the plan is a
   parallel sequential scan plus a sort; with `ORDER BY` distance alone, it
   is `Index Scan using chunks_embedding_hnsw`. Re-check on the shipped
   version when adding the index.
2. **Approximate results change answers.** An index is an answer-quality
   change: it needs the `answer-quality-change` label and an eval.
3. **Scoped queries lose recall.** A collection scope filters after the
   index search, so it can return fewer than `top_k` chunks. pgvector 0.8's
   iterative index scans address this. `pgvector/pgvector:pg18` ships
   pgvector 0.8.7 (Postgres 18.7), checked in December 2026.
4. **The build costs time and memory.** At 100k chunks the HNSW build took
   about 58 s and 391 MB in the spike.
5. **`halfvec` halves vector storage, roughly.** It is also an
   answer-quality change.

## 8. Testing

**8.1 Fakes, not mocks.** Small hand-written stand-ins that behave like
the real thing: `tests/fake_embeddings.py` (`FakeEmbeddings`,
`FailingEmbeddings`, `FixedEmbeddings`), `tests/fake_jobs.py`
(`FakeJobRunner`), `tests/fake_connectors.py`, `tests/fake_retriever.py`
(`FakeRetriever`; use the real `PgVectorRetriever` on real tables when the
test is about SQL, scoping or ranking), and recording or scripted LLMs that
keep the prompts they receive. Layering rules are tested in
`tests/test_boundaries.py` and `tests/test_boundaries_evidence.py`
([ADR 0005](../adr/0005-backend-feature-packages.md)).

**8.1a `/chat` tests inject a fake recorder** through the `get_recorder`
dependency (`FakeRecorder` in `tests/test_chat_api.py`), so they need no
database; the turn's rules run with fakes in `tests/test_chat_service.py`. The fake has the same two members as `Recorder`: `resolve(conversation_id)`
and a call that returns `(answer_id, conversation_id)`. The real `Recorder` is
tested without a database in `tests/test_conversations_service.py` and on real
tables in `tests/test_conversations_record_turn.py`; `tests/test_feedback.py` checks the stored row against real tables.

**8.2 Database tests are marked `db`** and use the `database_url` and
`migrate` fixtures from `tests/conftest.py`. Each run gets its own
throwaway database. Without Postgres they **skip** with a hint (a skip is
not a pass); they never touch your dev data. `migrate()` gives an empty
database at head: it migrates once per database and runs `TRUNCATE ...
RESTART IDENTITY CASCADE` between tests, so never rely on data another test
left. Mark a module `fresh_schema` only if it drives Alembic itself
(downgrades, a revision other than head): `migrate()` then starts from base
and leaves the database at base (`tests/test_migrations.py`).

**8.3 Tests that need a real model are marked `llm`** and skip without
Ollama. CI runs everything except these.

**8.4 Running tests.** Start the db (`docker compose up -d db`), then from
`backend/` `uv sync --locked --extra ollama`. `uv run pytest -q -rs` runs
serially; `uv run pytest -q -rs -n auto` runs in parallel, as CI does (each
worker gets its own database). Postgres on another port (#169): export
`DATABASE_URL=postgresql://plumbline:plumbline@127.0.0.1:<port>/plumbline`;
`.env` alone does not move the tests.

**8.5 Test the failure paths.** Every ingestion invariant above has a test
in which something fails. New code that can fail needs the same.

**8.6 Every spec scenario maps to a test.** `rag-verify` checks this
before a change can pass.

**8.7 Tests are parallel-safe.** Parameter values and test IDs are
deterministic: no `uuid4()` or random values in `parametrize` (use `ids=`).
Assert only on state the test created, never server-wide (all databases,
whole tables, global counts; tag what you create, as `eval_db_suffix` does
in `tests/test_runner.py`). No fixed ports or shared files outside
`tmp_path`.

**8.8 No real waits.** A timeout a test would wait out is a module constant
(`deps.BORROW_TIMEOUT`, `jobs.STARTUP_DB_WAIT`); the test shortens it with
`monkeypatch`, in every module that imports it by name. Don't assert on
multi-second wall-clock time.

## 9. Style

- `ruff check` (including import sorting) and `ruff format` are both
  enforced in CI.
- Prefer the standard library, then already-installed dependencies. A new
  dependency needs a reason in the plan.
- Mark a deliberate shortcut with a `ponytail:` comment that names its
  ceiling and the upgrade path.
- No speculative abstractions: no interface with a single implementation,
  and no configuration for a value nobody sets.

## 10. Quick reference

| Do | Don't |
| --- | --- |
| Keep routes thin; put logic in modules | Put business logic in a route handler |
| Inject retriever, LLM and embeddings | Import `psycopg` or `fastapi` into `answering/graph.py` |
| Raise `ParseError`, `UnsupportedFileType` | Return error strings or `None` |
| Embed before writing; write in one transaction | Insert the document, then embed |
| Expose `doc_<ULID>` only | Return internal ids or retrieval scores |
| Log exceptions; send a generic message | Send stack traces or hostnames to clients |
| Add a provider as a `PROVIDERS` table entry | Branch on a provider name, or import a provider SDK |
| Add a new migration revision | Edit an applied one |
| Update `datamodel/models/plumbline/` with the revision | Merge a revision the YAML doesn't mirror |
| Run evals after prompt or threshold changes | Edit golden answers to pass |
| Use fakes and the `db` / `llm` markers | Call real models in unit tests |
