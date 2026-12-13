# Architecture overview

Plumbline answers questions over documents you upload, citing where each
answer came from or saying the documents don't cover it. Content enters
through **connectors**, is chunked and embedded into **Postgres +
pgvector**, and is answered by a small **LangGraph** graph that runs inside
the **FastAPI** process. A React + **assistant-ui** chat (the vendored
styled kit on Tailwind, [ADR 0003](../adr/0003-styled-chat-kit.md)) is
served from the same origin. It is a small app shell: a sidebar and one
page at a time: the chat, a Documents page, a Connectors page and an Unanswered page.

```mermaid
flowchart LR
  UI[Browser: React + assistant-ui] -->|POST, GET, DELETE /documents; POST /documents/samples; POST /chat SSE; POST /feedback; GET, PATCH, DELETE /conversations; GET, POST, PATCH, DELETE /collections; PUT, DELETE /collections/{id}/documents/{document_id}; GET /quality; GET /models/chat/status; GET /models/embeddings/status; GET /connectors; GET /unanswered; POST /unanswered/{id}/dismiss, /restore, /recheck; POST /unanswered/recheck-all; GET /starter-questions; GET /jobs/{job_id}; POST /data/delete-everything| API[FastAPI create_app in api/app.py]
  API --> DOCS[features/documents: service -> repo] --> DB
  DOCS --> ING[ingest.pipeline.ingest]
  API --> G[answering.graph.build_graph]
  API --> CONV[features/conversations: service -> repo] --> DB
  API --> UNA[features/unanswered: service -> repo] --> DB
  API --> SQ[features/starter_questions: service -> repo] --> DB
  API --> DATA[features/data: service -> repo] --> DB
  API --> JOBS[features/jobs: service -> JobRunner] --> RUN[infra/jobs: worker thread] --> DB
  DOCS -->|submit starter_questions| JOBS
  RUN -->|sweep| SQ
  API --> COL[features/collections: service -> repo] --> DB
  ING --> C[connectors via entry points]
  ING --> DB[(Postgres + pgvector)]
  G --> R[infra.pgvector.PgVectorRetriever] --> DB
  ING --> M[infra/models.py: LiteLLM adapter, PROVIDERS table]
  G --> M
  M --> P[Model provider, e.g. Ollama]
```

Design decisions and their reasons live in
[design.md](https://github.com/AaronProbha18/Plumbline/blob/main/openspec/changes/archive/2026-11-26-rag-foundation/design.md) (D1–D10) and
[docs/adr/](../adr/0001-connector-contract.md). This page is the map; those are the why.

## Where things live

The full tree is in [AGENTS.md](https://github.com/AaronProbha18/Plumbline/blob/main/AGENTS.md#layout). Where new work
goes:

| Adding… | Goes in |
| --- | --- |
| a file connector | its own package, registered under the `plumbline.connectors` entry point ([guide](../guides/connector-development-guide.md)); built-ins in `backend/src/plumbline/connectors/builtin/` |
| an API route | `backend/src/plumbline/features/<name>/routes.py`, an `APIRouter` that `create_app()` in `api/app.py` includes (thin: validate, call a module; errors are mapped once in `api/errors.py`). Providers (`get_conn`, `get_retriever`, `get_recorder`, ...) and the model caches live in `api/deps.py`. `get_conn` borrows a connection from the pool that the app's lifespan opens (`infra/db.py`, stored on `app.state.pool`); the pool is per process, so N workers hold up to N x `PLUMBLINE_DB_POOL_MAX` Postgres connections. `tests/test_boundaries.py` limits what a routes file may import (ADR 0005); today's flat-module imports sit in its temporary `LEGACY_ROUTE_IMPORTS` allowlist, and a service's (none today) in `LEGACY_SERVICE_IMPORTS`; each entry names the issue that removes it, and an entry the file no longer needs fails the test |
| a schema change | a new revision in `backend/migrations/versions/` |
| the answer graph, its prompts and the retrieval settings | `backend/src/plumbline/answering/`: `graph.py` (retrieve, then generate or abstain), `prompts.py` (the prompt, the retry prompts, the fixed replies), `retrieval.py` (`DEFAULT_TOP_K`). The graph takes a `Retriever` and a `Scope` per question and never sees SQL |
| chunking and the ingestion pipeline | `backend/src/plumbline/ingest/`: `chunking.py`, `pipeline.py` (`ingest`: hash, dedupe, parse, chunk, embed, one transaction); `ingest` re-exports `ParseError`, so `features/documents/service.py` imports it from there |
| what retrieval takes and returns, and the `Retriever` port | `backend/src/plumbline/core/retrieval.py` (`Scope`: `None` is all documents, `()` none, ids only those collections; `RetrievedChunk`) and `core/protocols.py` (`Retriever.retrieve(question, scope, top_k)`) |
| a new search strategy (hybrid search, reranking) | a new `Retriever` in `backend/src/plumbline/infra/` beside `pgvector.py` (`PgVectorRetriever(conn, embeddings)`: exact cosine top-k, scope applied in SQL before ranking), built in the composition root that needs it (`api/deps.py`, `api/app.py`, `evals/runner.py`); callers pass `top_k` explicitly |
| a UI page or component | `frontend/src/chat/`, `conversations/`, `documents/`, `collections/`, `connectors/`, `unanswered/` or `shell/` (navigation and layout), or a new folder per feature; vendored kit parts in `frontend/src/components/` ([guide §4.1](../guides/frontend-development-guide.md#4-components)) |
| the quality summary the UI shows | `backend/src/plumbline/features/quality/service.py` (`GET /quality`); the Connectors page reads it |
| the chat model's status (active or unavailable, with a fixed reason) | `backend/src/plumbline/infra/model_status.py`, called through `api/deps.get_chat_status` by `GET /models/chat/status[?refresh=true]`. A provider whose `PROVIDERS` entry names a `status_probe` is checked that way (Ollama: `GET {base}/api/tags`, 2 s timeout, the base being `PLUMBLINE_MODEL_BASE_URL` or the entry's `default_api_base`); one without gets one tiny prompt. The result is cached in memory for 30 s per process and `refresh=true` skips the cache. Reasons are fixed ("Model server not reachable", "Model not installed", "Model check failed", "No model configured"); no URL, key or exception text reaches the client. `GET /health` is unchanged and never calls the model |
| the list of loaded connectors | `features/quality/` (`GET /connectors`: `routes.py` calls `service.list_connectors`, over the registry) |
| saved conversations (list, open, rename, delete) | `backend/src/plumbline/features/conversations/`: `routes.py` calls `service.py` (title rules, not-found and invalid-title errors, and `record_turn`, one transaction that creates or resolves the conversation, calls `features.feedback.service.record_answer` and touches the conversation), which calls `repo.py` (SQL). `POST /chat` records through the `Recorder` that `get_recorder` in `api/deps.py` builds |
| the unanswered list (refused and wrong-marked questions), dismiss and restore | `backend/src/plumbline/features/unanswered/`: `routes.py` calls `service.py` (days, reason and not-found rules, the re-check, `ensure_row`), which calls `repo.py` (SQL), for `GET /unanswered` and `POST /unanswered/{id}/dismiss`, `/restore` and `/recheck`, and `POST /unanswered/recheck-all` (starts the Re-check all job); the Unanswered page and the sidebar count use them; `features/feedback/service.py` creates each question's row when it writes |
| starter questions (written per document by a job, served per scope) | `backend/src/plumbline/features/starter_questions/`: `service.py` (passage choice, the model's reply parsed and checked, the retrieval check, `sweep`, `list_questions`) calls `repo.py` (SQL); `routes.py` serves `GET /starter-questions`; `create_app()` registers the `starter_questions` job handler; `features/documents/service.py` submits the job after a new document. Tables `starter_questions` and `starter_question_runs` |
| collections (create, rename, delete, membership) | `backend/src/plumbline/features/collections/`: `routes.py` calls `service.py` (name rules, not-found and duplicate errors), which calls `repo.py` (SQL). `POST /documents` and `GET /documents` call `service.py`, and `api/deps.py` calls its `resolve_scope` |
| delete everything (history, optionally documents) | `backend/src/plumbline/features/data/`: `routes.py` serves `POST /data/delete-everything`, `service.py` (the phrase check and the one transaction) calls `repo.py` (one bulk `DELETE` per table). The Settings page calls it |
| answer feedback and its export | `backend/src/plumbline/features/feedback/`: `routes.py` calls `service.py` (`record_answer`, `save_feedback`, `export_candidates`), which calls `repo.py` (SQL); `cli.py` is `plumbline-feedback-export` |
| public ids (`new_public_id`) and the request error bases (`PlumblineError`, `NotFound`, `Conflict`, `InvalidInput`, `Unsupported`) | `backend/src/plumbline/core/` (`ids.py`, `errors.py`); the bottom layer ([ADR 0005](../adr/0005-backend-feature-packages.md)) |
| an eval set | `evals/connectors/<name>/{corpus/,golden.yaml}` |

## Flows

### Ingest: `POST /documents`

1. `features/documents/routes.py` `upload_document` calls `features/documents/service.py`
   `upload`, which passes the bytes and filename to `ingest.pipeline.ingest`.
2. SHA-256 of the bytes. If that hash is already stored, return the
   existing document (**200**, `created: false`), with no other work.
3. Pick the connector by file extension. If none matches:
   `UnsupportedFileType` → **415**, listing supported types.
   **Embedding model check.** `ingest` takes the configured `PLUMBLINE_EMBEDDINGS` id
   (`embedding_model`; empty means none is configured, so nothing is checked and the
   document records NULL). Before parsing or embedding, if any recorded
   `documents.embedding_model` differs from it, `EmbeddingModelMismatch` → **409**, body
   `{"detail", "code": "embedding_model_mismatch"}` (see "Error codes" below). The rule:
   `SELECT DISTINCT embedding_model ... WHERE embedding_model IS NOT NULL`, compared as
   exact strings (`nomic-embed-text` and `nomic-embed-text:latest` differ); NULL rows are
   unknown and left out; an empty library is never a mismatch. A byte-identical re-upload
   returns the existing document before this check, since it writes nothing.
4. `connector.parse` → sections with locators. If the file is unreadable:
   `ParseError` → **422**.
5. `ingest.chunking.chunk` splits each section on its own, so every chunk keeps
   its section's locator.
6. **Embed before writing anything**, so a provider failure stores nothing.
7. Insert the document, with its `embedding_model`, and all chunks in **one transaction** → **201**.
8. A new document (`created: true`) queues the `starter_questions` job
   (`JobRunner.submit`, below) right after the commit and does not wait for it.
   A duplicate upload queues nothing. If the submit itself fails, it is logged and
   the upload still succeeds; the next sweep picks the document up.

**Into a collection.** `POST /documents` also takes an optional
`collection_id` form field. The service's `upload` resolves it first (**404**
for an unknown id, before any parsing or embedding), ingests as above, then
adds the document to the collection, whether it is new or already indexed
(`INSERT ... ON CONFLICT DO NOTHING`). Ingestion itself does not know about
collections.

### Index the samples: `POST /documents/samples`

`features/documents/routes.py` `index_samples` calls `features/documents/service.py`
`index_samples`, which runs `ingest.pipeline.ingest` on each file
in `PLUMBLINE_SAMPLES_DIR` (`/app/samples` in the image), in name order, so
the steps above apply to each file. Unreadable or unsupported files go into
`failed`; the rest go into `indexed`. A missing directory returns **404**. After
the last file, one `starter_questions` job is queued if any file created a document.

### Embedding model status: `GET /models/embeddings/status`

`api/deps.get_embedding_status` calls `features/documents/service.embedding_status` with the
configured model. It reads the database only and calls no model:
`{status: "ok" | "mismatch", configured, indexed, unrecorded}`. `indexed` is the sorted distinct
recorded models and `unrecorded` the count of NULL rows; `status` uses the same rule as
`ingest` (`ingest.pipeline.is_mismatch`). With no model configured `configured` is `null` and
`status` is `ok`. `/health` stays a liveness check. The chat page shows a dismissible toast on `mismatch`;
see [Troubleshooting](../run/troubleshooting.md#embedding-model-mismatch).

### Error codes

Some errors carry a stable `code` next to `detail`: branch on it, not on `detail`. A
`PlumblineError` subclass may set `code` (a value of `core/vocab.ErrorCode`, today only
`embedding_model_mismatch`); `api/errors.py` adds it to the body only when present, so every
other error body is exactly `{"detail"}`.

### Delete: `DELETE /documents/{document_id}`

1. `features/documents/routes.py` `remove_document` calls `features/documents/service.py`
   `delete`, which calls `features/documents/repo.py` `delete_document`: one
   `DELETE` by `public_id`. The chunks go with it through
   `ON DELETE CASCADE`.
2. Deleted → **204**. Unknown or already deleted → **404**
   ("Document not found").
3. Retrieval reads only `chunks`, so a deleted document can't be
   retrieved or cited. Uploading the same bytes again indexes them again
   (**201**).

### Ask: `POST /chat`

1. `features/chat/routes.py` `chat` passes the request and its injected
   retriever, LLM, `Recorder`, scoper and threshold to `features/chat/service.py`
   `answer`, which returns the stream's events in order and the route formats
   them as SSE. `answer` takes the last user message as the question and
   builds the graph with the retriever and LLM. The request may
   carry a `conversation_id`; an unknown one is **404** before anything
   runs, so no model call and no row. It may also carry `scope`, a list of
   `col_` ids; `features/collections/service.py` `resolve_scope` drops unknown ids, and `null` or
   `[]` means All documents. If the resolved scope holds no documents, the
   stream is `scope_empty` then `done` (no `answer_id`), with no graph run
   and nothing recorded.
2. `answering.graph.build_graph` runs `retrieve` (a `Retriever`, `infra/pgvector.py`: exact cosine
   top-k). With a scope, `Scope.collection_ids` filters the chunk query in SQL
   (documents in those collections) before ranking, so top-k only sees
   in-scope chunks; without one the query is unchanged. Unsorted documents
   are searched only with All documents.
3. If there are no chunks, or the best score is below
   `PLUMBLINE_ABSTAIN_THRESHOLD`, it goes to **abstain**, and the LLM is
   not called.
4. Otherwise, **generate**: sources are numbered `[c1]…[cN]`, and the model
   (temperature 0) must answer only from them: the answer sentence first,
   then its `[cN]` citations. A reply of `NOT_IN_SOURCES` abstains. A reply
   that is citation-only, or has text but no valid citation, is retried once
   with a corrective instruction; if the second reply still fails, it
   becomes an abstention. At most two model calls.
5. The result is recorded as one `answers` row
   (`features.feedback.service.record_answer`), through the `Recorder` (`features/conversations/service.py`) that
   `get_recorder` builds. In one transaction it also
   creates the conversation, titled from the question, when the request
   named none, stores the answer's `conversation_id` and sets the
   conversation's `updated_at`. `record_turn` raises `NotFound` for a
   `conversation_id` that no longer exists and stores nothing; if the
   conversation was deleted after step 1's check, the stream is the single
   `error` of step 6. Answers are grouped only: the model still
   sees just the last message.
6. The whole result is computed **before** the response starts (D8,
   option A), then streamed as SSE: `delta…`, `citations`, `done`; or
   `abstain`, `done`; each `done` carries the answer's public `answer_id`
   and the `conversation_id`. If anything fails, including recording, the
   stream is a single `error` with a generic message, no `answer_id`, and
   no conversation created. There is never a confidence
   score. A scoped refusal reads "I can't answer that from <names>."
   The recorder copies the resolved scope (`[{id, name}]`) onto the
   `answers` row and sets `conversations.scope` to it on each turn, so a
   later rename or delete of a collection leaves it unchanged.

### Collections: `/collections`

Each route calls one function in `features/collections/service.py`. Collections organise
documents; retrieval ignores them.

1. `GET /collections` lists them by name, each with `id` (`col_<ULID>`),
   `name` and `document_count`.
2. `POST /collections` and `PATCH /collections/{id}` trim the name, which
   must be 1 to 100 characters (**422**) and unique ignoring case (**409**,
   from the unique index on `lower(name)`); `PATCH` on an unknown id is
   **404**. `POST` is **201**.
3. `DELETE /collections/{id}` is **204**, or **404** for an unknown id. The
   documents stay; a document left in no collection is Unsorted.
4. `PUT` and `DELETE /collections/{id}/documents/{document_id}` add or
   remove one membership. Both are idempotent and **204**; an unknown
   collection or document is **404**.
5. `GET /documents` gives each document a `collections` list of
   `{id, name}`, ordered by name; the Documents page filters on it.

### Saved conversations: `/conversations`

A conversation is a title plus the `answers` rows that point at it, in
`created_at` order. Each route calls one function in `features/conversations/service.py`.

1. `GET /conversations` lists them, newest `updated_at` first: `conversation_id`,
   `title`, `updated_at`.
2. `GET /conversations/{id}` returns the title, the chat's `scope`
   (null for All documents) and the turns (question,
   answer, `abstained`, `scope`, `answer_id` and citations). Each citation carries
   `indexed`: true while its document still exists in `documents`, so a
   deleted source still shows, marked. An unknown id is **404**.
3. `PATCH /conversations/{id}` renames it. The title is trimmed and must be 1
   to 200 characters, else **422**; an unknown id is **404**.
4. `DELETE /conversations/{id}` is **204**, or **404** for an unknown id. The
   answers and their feedback stay (`answers.conversation_id` becomes null),
   because feedback feeds the export.

### Rate an answer: `POST /feedback`

1. The UI shows thumbs up and down on a recorded answer (answers and
   abstentions alike); thumbs down can add a reason and comment.
2. `features.feedback.service.save_feedback` upserts the one `feedback` row for
   that answer, so a change replaces the earlier rating: **204**. An unknown `answer_id`
   is **404**, an invalid body **422**.

### List unanswered questions: `GET /unanswered`

1. `days` is 7, 30 or 90, or absent for all time; any other value is **422**.
   `dismissed` is `false` by default (dismissed groups are hidden) or `true`
   (only dismissed groups).
2. `service.list_groups` reads `answers LEFT JOIN feedback` for events that
   are a refusal (`abstained`) or a thumbs down, skipping refusals that had a
   scope (the answer may sit in a collection that was not searched; a thumbs
   down on a scoped answer still counts), keeps those created in the
   range, and groups them by question ignoring case and extra spaces. The
   group's key is that normalised text, and it joins `unanswered_questions` on
   the key for the group's opaque `uq_` id and its dismissal. Counts stay
   derived from `answers` and `feedback`.
3. Each group carries the `id`, the latest question text, the count and last
   date of its in-range events, and the latest event's `reason`:
   `not_in_documents` for a refusal, or `marked_wrong` with the stored
   `feedback_reason` (null when none was given). `dismissal_reason` is set
   only on dismissed groups. `dismissed_at` is the dismissal time (null when
   open) and `count_since_dismissed` is the number of in-range events after
   it (0 when open). `may_be_answered` is true when the newest document's
   `created_at` is later than both the group's last event and its
   `last_rechecked_at`; an upload marks rows and removes none. A resolved group
   (`resolved_at` set) is hidden unless it has an event newer than
   `resolved_at`. There are no scores, internal ids or answer text.
4. The response is `{items, counts}`. `counts` is `{open, dismissed}`, the
   number of groups in each state for the same `days`, whichever `dismissed`
   value was asked for; the Open and Dismissed tabs show them. `items` holds
   at most 100 groups, the newest by last asked date, while `counts` stays the
   full total; the page says "Showing the 100 most recent of N" when the
   current tab has more.
5. The sidebar's Unanswered count is `counts.open` from the same call with
   `days=30`, so it is the true number past the 100-item limit, refreshed
   after every chat answer, dismiss and restore; a refusal in the chat links
   to the page, also when the question is dismissed.

### Dismiss and restore: `POST /unanswered/{id}/dismiss`, `/restore`

1. `record_answer` (when the answer abstained) and `save_feedback` (when the
   rating is down) create the question's `unanswered_questions` row
   (`ON CONFLICT (key) DO NOTHING`), `record_answer` in its caller's
   transaction and `save_feedback` in its own, so every listed group
   has a row. Migration `0004` backfilled the existing ones.
2. Dismiss stores `dismissed_at`, and optionally `dismissal_reason` (`fixed`,
   `not_a_problem`, `other`) and `dismissal_note` (max 500 characters). When
   the group's latest event is Marked wrong, a reason is required (**422**
   without). An unknown id is **404**; success is **204**. Answers and feedback
   are not touched, so a later refusal of the same question stays hidden while
   its count grows.
3. Restore clears the three columns (**204**; unknown id **404**) and the group
   returns with its full count.

### Re-check a question: `POST /unanswered/{id}/recheck`

1. `service.recheck` takes the group's latest question text and runs it
   through `build_graph` with the chat's retriever and model, without the
   recorder: no answer, conversation or turn is written, so the ask count does
   not change. An unknown or dismissed id is **404** `Not found`.
2. A cited answer sets `resolved_at`, `resolved_document_id` (the first
   citation's document, `ON DELETE SET NULL`), `resolved_document_title` (copied
   so it survives a delete) and `last_rechecked_at`, and returns
   `{resolved: true, document_title}`. A refusal sets only `last_rechecked_at`
   and returns `{resolved: false}`. Any pipeline error is **503** `Re-check
   failed` and nothing is written.
3. Deleting the resolving document does not bring the group back; only a new
   unanswered event after `resolved_at` does.
4. Re-check all is a background job, below.

### Re-check all: `POST /unanswered/recheck-all`, `GET /jobs/{job_id}`

1. The body is `{"days": 7 | 30 | 90 | null}` (another value is **422**, as for
   the list). `service.start_recheck_all` snapshots the ids of the open groups
   the list would show for that range (at most 100) and calls
   `JobRunner.submit("recheck_all", {days, ids})`. The route answers **202**
   `{job_id}` for a new job, or **200** with the id of the job already running:
   at most one `queued` or `running` job per kind, enforced by a partial unique
   index on `jobs`, so two starts at once still make one job.
2. `infra/jobs.InProcessJobRunner` hands the job to one worker thread, which
   borrows its own pool connection and runs `service.recheck_all`: the
   existing re-check for each id in turn, calling `progress(done, total)` after
   each. A dismissed or failing group is added to `failed` and the rest go on.
   The result is `{resolved, still, failed: [public ids]}`.
3. `GET /jobs/{job_id}` returns `{id, kind, state, done, total, result, error,
   created_at, started_at, finished_at}`, `state` being `queued`, `running`,
   `succeeded` or `failed`; an unknown id is **404** `Job not found`. A failed
   job's `error` is always the fixed text `job failed` (the exception is
   logged) or `interrupted by restart`, never exception text or a path.
   **Pruning:** wherever a job becomes `succeeded` or `failed` (`_finish`, the
   stale-runner path in `submit`, `recover_interrupted`), `infra/jobs.prune_finished`
   runs in the same transaction and keeps the 20 most recent finished rows of that
   kind (`KEEP_FINISHED`, by `finished_at`). Queued and running rows are never deleted.
4. The page polls the job every second while it runs (a failed poll is retried after 1 s, 2 s, then 4 s; a fourth failure in a row stops it, with an error; a 404 means the job row is gone, so the stored id is dropped with no error), keeping the id in
   `sessionStorage` for the tab, so leaving the page stops polling, not the job,
   and coming back in the same tab resumes its progress. A second tab, or a
   browser without the stored id, shows nothing until Re-check all is clicked,
   which returns the running job's id. There is no endpoint that finds the
   active job.
5. **Single API process.** Startup marks every `queued` or `running` job
   `failed` (`interrupted by restart`), so a second API process would fail the
   first one's live job when it started. `submit` heals the same way without a
   restart: each row carries the `runner_id` of the process that queued it, and
   an active row with another id (or none) is failed before the new job is
   inserted; this process's own active job is never touched. Run one API process until a queue is
   decided (F43). Other requests are served while a job runs: the work is off
   the request path, on its own thread and connection.

### Starter questions: the job and `GET /starter-questions`

1. **The job.** `features/documents/service.py` submits `starter_questions` with an
   empty payload after an ingest that created a document. `create_app()` registers
   its handler (`features/starter_questions/service.sweep`) on the job runner, with the
   chat model and embeddings the routes use. Like every job it is one at a time, fails with
   the fixed text `job failed`, and the sweep calls `progress(done, total)` before each document and once at the end.
   **At startup**, `create_app()`'s lifespan first runs `recover_interrupted()` (a `running` or
   `queued` sweep becomes `failed`, `interrupted by restart`). Only if that succeeded, it takes a
   pool connection waiting at most `STARTUP_DB_WAIT` (1 s, the value recovery uses, defined in
   `infra/jobs.py`) and asks `starter_questions.service.has_unprocessed`. If a document is
   unprocessed it submits the sweep once; if none is, it submits nothing, so a restart of a
   fully processed library adds no `jobs` row. If recovery failed (Postgres is down) the check is
   skipped. A failure of the check or the submit (a pool timeout included) is logged with its
   stack trace and the app starts anyway; startup never waits for the job itself.
   **Also at startup**, right after `recover_interrupted()` succeeds and only when
   `PLUMBLINE_EMBEDDINGS` is set, the lifespan runs one idempotent
   `UPDATE documents SET embedding_model = <configured> WHERE embedding_model IS NULL`
   (`features/documents/service.fill_unrecorded_models`, same `STARTUP_DB_WAIT`) and logs the
   count at WARNING when it is above 0. Documents indexed before the model was recorded are
   taken to be in the configured model. If the database is down or the connection times out,
   it is logged and skipped: the rows stay NULL, are counted as `unrecorded`, and the next
   start fills them.
2. **The sweep.** It picks the newest document that is not processed (no row in
   `starter_question_runs`, or a row whose `processed_at` is NULL), processes it, and
   asks again, so a document uploaded while it runs is picked up before it finishes. It
   attempts each document at most once per job. The result is `{documents, generated, kept}`;
   `documents` counts documents attempted, failed ones included.
   The first sweep after this feature is deployed also covers documents indexed earlier:
   they have no run row, so the startup check (item 1) starts a sweep that
   works through the whole library in the background, one document at a time. On a large
   library on a CPU machine that first sweep can take a while; nothing waits for it.
3. **One document.** Up to four chunks are chosen (the first, then three evenly
   spaced by `ordinal`) and sent in one chat-model call, numbered `[1]` to `[k]`, asking
   for up to three questions, each ending with its passage number. The parser takes
   the number at the start or the end of a line (small models write `[1] question`).
   Each reply line is dropped when it does not hold exactly one number, its number was not sent, it is empty or over 300 characters, it repeats
   a passage word for word, or it repeats an earlier question. A question is then kept
   only if retrieval over all documents (top `answering.retrieval.DEFAULT_TOP_K`, the one value the chat
   (`answering.graph.build_graph`), the eval runner default to; `create_app()` passes
   it to the sweep, so the check never drifts from answering) has a top
   score at or above `PLUMBLINE_ABSTAIN_THRESHOLD` and returns the chunk it was written
   from. The checks make no model call. A document whose reply parses to zero questions
   logs one warning with the reply length, the number of non-empty lines and the count
   dropped by each rule, never the reply text.
4. **Transactions.** The model call and the checks run outside any transaction (a
   model can take minutes). One short transaction then locks the document row and
   writes the kept questions and the run row (`generated`, `kept`, `processed_at`). An error
   before that stores no questions. **Failures:** a connection error (`ConnectionError`,
   `httpx.ConnectError` or `httpx.ConnectTimeout`: the model or embeddings server cannot be
   reached) stops the
   sweep, the runner marks the job `failed` with `job failed`, and no document is counted
   against. Any other error on one document, a read timeout included (the server answered
   too slowly for that document), is logged with its stack trace, adds 1 to that
   document's `failed_attempts` (a row with `processed_at` NULL) and the sweep moves on;
   the document is retried by the next sweep until its third failed attempt, which sets
   `processed_at` (with 0 questions), after which it is skipped. A failed `submit` after
   an upload is separate: the upload still succeeds, the failure is logged, and the next
   sweep picks the document up. A document processed with zero kept questions has
   `processed_at` set and is never sent again.
   The job never changes a document, its chunks or embeddings.
5. **Serving.** `GET /starter-questions[?scope=col_...]` (repeatable) resolves the scope
   with `collections_service.resolve_scope` (unknown ids dropped; only unknown ids give
   an empty list), then returns up to three questions from different documents, newest
   documents first, one random question per document on each call:
   `{"questions": [{question, document_id, document_title}]}`. Public ids only; `[]` is
   `{"questions":[]}` with **200**.
6. **Known limits.** A document committed after the sweep's last query but before the
   runner marks the job finished is handed the still-active job by `submit`, so it waits
   for the next upload, samples call or app start (the startup check, item 1, picks it up).
   Questions are checked once, against the documents present then. A
   later upload can push a source chunk out of the top 5; stored questions are not
   re-checked.

### Delete everything: `POST /data/delete-everything`

1. The body is JSON `{"confirm": "delete everything", "include_documents": false}`.
   `confirm` must equal the phrase exactly (no trimming, case-sensitive); any other
   value, a missing body or field, or a body not sent as `Content-Type: application/json`
   is **422** and nothing is deleted. FastAPI (checked on the installed 0.163.1) reads a
   `text/plain` body as a string and returns 422, so a plain HTML form or a "simple"
   cross-site `fetch` cannot trigger the action; `tests/test_data_api.py` pins this.
   The app adds no CORS headers, so a preflight gets no `Access-Control-Allow-Origin`
   (tested against the server; not checked in a browser).
2. `service.delete_everything` runs, in one transaction (`conn.transaction()`), the deletes in this order:
   `feedback`, `answers`, `conversations`, `unanswered_questions`, finished
   `jobs` (`succeeded` or `failed`), then, only with `include_documents`, `documents`, which
   cascades to `chunks`, `document_collections`, `starter_questions` and
   `starter_question_runs`. `collections` and queued or running jobs are never touched.
   It returns `{conversations, answers, feedback, unanswered_questions, jobs, documents}`, counts only.
3. A running job survives: a `recheck_all` job counts each question it can no longer find as
   `failed` and goes on; a `starter_questions` sweep skips a deleted document
   (`process_document` stores nothing when `lock_document` finds it gone). A new job of that kind
   cannot start while it is active.
4. The files on disk are not touched: Plumbline stores no uploaded files, and
   `evals/feedback/candidates.yaml` is written only by the developer CLI.
5. The UI is the Settings page (`/app/settings`, sidebar item above the Model card), "Your data" section.
   "Delete everything" opens an alert dialog where the person types the phrase; on success the app opens an
   empty new chat (so the scope resets to All documents), refreshes the Chats list, the Unanswered count and,
   if documents were deleted, the documents, and shows a success toast.

### Review feedback: `plumbline-feedback-export`

`features.feedback.service.export_candidates` turns every feedback row into a
candidate in the `golden.yaml` shape and writes it to `evals/feedback/candidates.yaml`
(git-ignored). A maintainer reviews it and copies entries into a golden set
by hand; nothing is added automatically ([evals README](https://github.com/AaronProbha18/Plumbline/blob/main/evals/README.md#feedback-candidates)).

### List connectors: `GET /connectors`

1. The route returns the registry that `get_connectors` loaded at startup. It
   uses no database and no model.
2. Each entry has `name`, `extensions`, `contract_version` and `builtin` (true
   for connectors shipped in this repo, derived from the class's module), sorted by name.
   A connector the registry skipped (it failed to load, or declares another
   contract version) is not listed. The names equal the keys of `/quality`.

### Show the last eval: `GET /quality`

1. The route reads the runner's summary file on every request:
   `PLUMBLINE_EVAL_SUMMARY`, default `evals/reports/latest.summary.json`.
   It uses no database and no model.
2. `load_quality` in `features/quality/service.py` returns `not_measured` (with
   the eval command) when the file is missing or invalid, the run stopped at the judge gate (exit 2)
   or was sampled. Otherwise it returns allowlisted fields only: PASS/FAIL per
   connector as the runner wrote it, the three gated metrics, run date, model
   ids and threshold. Each connector also carries its answerable and
   unanswerable question counts when the summary has them (the runner writes
   them; an older summary has none, and the page omits them).
3. `config_matches` compares the evaluated chat model, embedding model and
   abstain threshold with the running ones; the judge is not compared. The
   route always answers **200**.

### Evaluate: `plumbline-eval`

1. `evals.runner.run` checks the judge against human labels first
   (`evals.judge.validate_judge`). If they're unreviewed or agreement is
   below 0.80 → **exit 2**, no result.
2. Per connector: a throwaway database is created and migrated, the corpus
   is ingested with the production `ingest.pipeline.ingest`, and every golden
   question is asked through the **production** `answering.graph.build_graph`.
3. `evals.scoring.score_question`, then `aggregate` and `gate`:
   correctness, faithfulness and abstention must each be ≥ 0.80.
4. Write the JSON report → **exit 0** (all pass) or **1**. The database is
   always dropped.

### Open a page: `/app/<page>`

The chat is at `/`, a saved conversation at `/app/chats/{id}`, Documents at
`/app/documents`, Connectors at `/app/connectors` and Unanswered at `/app/unanswered`. The UI owns routing
(`frontend/src/shell/route.ts`, over the History API), and client pages live
under `/app/` so they cannot collide with an API path. In production,
`api/app.py` serves `index.html` for `GET /app/{path}` when
`PLUMBLINE_UI_DIR` is set, so a reload or a shared page link works; any
other unknown path still gets the API's own 404. The Documents page uses the `/documents` and `/collections` routes, the Unanswered page uses `GET /unanswered`, the Settings page uses `POST /data/delete-everything`, and the
Connectors page joins `/connectors`, `/quality` and `/documents` in the
browser, by connector name. The
chat stays in memory while the person moves between pages
([guide §1.4](../guides/frontend-development-guide.md#1-code-organisation)).
A saved conversation is loaded with `GET /conversations/{id}` when its URL
opens. After the first answer of a new chat the URL is replaced with
`/app/chats/{id}` (no history entry) and the sidebar list refreshes; New
chat goes back to `/` with an empty thread and leaves the list as it was.

## Boundary rules

These are enforced by `backend/tests/test_boundaries.py`, so breaking one
fails CI.

- **The graph knows nothing about HTTP or the database.** `answering/graph.py` gets
  a `Retriever` and an LLM injected. That's why it is tested with
  fakes and no Postgres.
- **Every retrieval goes through a `Retriever`.** Chat, single re-check, the
  re-check-all and starter-question jobs, and the eval CLI call
  `Retriever.retrieve(question, scope, top_k)`; only `infra/pgvector.py`
  holds the search SQL. Each composition root builds the retriever on its own
  connection (a job on the job's pool connection). The graph requires a
  `Scope`: a caller that forgets one fails instead of searching every
  document, and the sweep and re-check jobs pass `Scope()` (all documents)
  explicitly.
- **Built-in connectors use only the public contract**
  (`plumbline.connectors.contract`), the same surface a third-party
  connector gets. If a built-in needs more, the contract is missing
  something.
- **`core/settings.py` reads the environment; nothing else does, with two named
  exceptions.** The composition roots (`api/app.py`, `evals/runner.py`) pass
  `os.environ` to `models.validate`, and one line in `infra/models.py` sets
  LiteLLM's price-map default. It builds
  one frozen `Settings` (`Settings.from_env()`); the API gets it per request
  through `api/deps.get_settings`, `create_app()` builds it once at startup,
  and `evals/runner.py` builds it once and passes it down. The one exception
  is the vector dimension, which migration `0001` reads from
  `PLUMBLINE_EMBEDDING_DIM`. `tests/test_boundaries.py` enforces the rule. `database_url` is
  hidden from `repr`, and error messages name a variable, never its value.
- **`core/` is the bottom layer.** It does no I/O and imports no `psycopg`,
  `fastapi`, `httpx` or other `plumbline` package, so every module can use it.
- **Each layer imports only the layers below it.** `core`, `ingest`,
  `answering`, features and `infra` each have an import test, with the full
  table in [ADR 0005](../adr/0005-backend-feature-packages.md). A failure names the file and
  the import.
- **Only composition roots import `infra/`.** They are `api/app.py`,
  `api/deps.py` (it builds the per-request retriever), `evals/runner.py` and a
  feature's `cli.py`. ADR 0005 records the `api/deps.py` amendment.
- **The package root holds only layers.** `__init__.py` is its only module, and
  its directories are the layers plus `evals/` and `connectors/`
  (`tests/test_boundaries.py`).
- **Each rule is proved to fail.** `tests/test_boundaries_evidence.py` applies a
  bad edit to a copy of the package and expects the named test to fail with the
  expected message, so a rule that stops checking is caught in CI.
- **Evals exercise production code**, never a copy of it. A metric that
  moves reflects a real behaviour change.

### Settings

| Variable | Default | What fails, and when |
| --- | --- | --- |
| `DATABASE_URL` | local compose database | a wrong URL fails at the first connection; the app still starts, and a request waits up to 5 s for a connection, then returns 500 |
| `PLUMBLINE_DB_POOL_MIN`, `PLUMBLINE_DB_POOL_MAX` | `1`, `5` | not an integer, below 1, or min above max: `PLUMBLINE_DB_POOL_MIN must not exceed PLUMBLINE_DB_POOL_MAX` (or the matching message), at startup. The pool is per process: N workers use up to N x `PLUMBLINE_DB_POOL_MAX` connections |
| `PLUMBLINE_LLM`, `PLUMBLINE_EMBEDDINGS` | unset | API: starts, `/health` shows `chat_model: null`; first use of the model raises `PLUMBLINE_<X> is not set`. With no `PLUMBLINE_EMBEDDINGS` the startup fill and the mismatch check are skipped. Eval runner: required at start (exit 2) |
| `PLUMBLINE_JUDGE_LLM` | unset | same: required by the eval runner, raised on first use elsewhere |
| `PLUMBLINE_MODEL_BASE_URL` | unset | none at startup; a bad endpoint fails when a model is used |
| `PLUMBLINE_ABSTAIN_THRESHOLD` | `0.3` | not a number: `PLUMBLINE_ABSTAIN_THRESHOLD must be a number`, at startup (API) or runner start |
| `PLUMBLINE_EVAL_SUMMARY`, `PLUMBLINE_SAMPLES_DIR` | `evals/reports/latest.summary.json`, `evals/connectors/pdf/corpus` | a missing summary shows quality as not measured; a missing samples directory returns 404 from `POST /documents/samples` |
| `PLUMBLINE_UI_DIR` | unset | unset or not a directory: the UI is not served |

## Data model and migrations

| Table | Holds | Notes |
| --- | --- | --- |
| `documents` | one row per unique file | `content_hash` (SHA-256) is unique: the idempotency key. `public_id` is `doc_<ULID>`, the only id clients ever see. `embedding_model` (nullable text) is the `PLUMBLINE_EMBEDDINGS` id that made the chunk vectors; NULL means unknown, and the app fills it at startup. |
| `chunks` | text + locator + `embedding vector(N)` | `ON DELETE CASCADE` from `documents`; unique `(document_id, ordinal)` |
| `answers` | one row per answer or abstention `/chat` returned | `public_id` is `ans_<ULID>`. Holds the question, answer text, `abstained`, model ids and abstain threshold, and `citations` as JSONB (`id`, `document_id`, `title`, `filename`, `locator`, `text`) **copied** so a later document delete doesn't lose it; deleting a document removes `text` from its citations in the same transaction and keeps the rest. Answers saved before `id` and `text` were kept have neither. `scope` is JSONB `[{id, name}]` copied at answer time, null for All documents. `conversation_id` points at `conversations` with `ON DELETE SET NULL` (null for answers recorded before conversations existed, or after their chat was deleted). |
| `conversations` | one row per saved chat | `scope` is the chat's current scope, same shape as `answers.scope`. `public_id` is `conv_<ULID>`. `title` is 1 to 200 characters (`CHECK`); `updated_at` is set when an answer is added or the chat is renamed. Created with the first answer, so there are no empty ones. |
| `unanswered_questions` | one row per distinct refused or thumbs-down question | `public_id` is `uq_<ULID>`. `key` is unique: the question lower-cased with spaces collapsed, the same expression the list groups by. `dismissed_at`, `dismissal_reason` (`fixed`, `not_a_problem`, `other`) and `dismissal_note` (max 500) hold a dismissal; `CHECK`s enforce the allowed values and length. `resolved_at`, `resolved_document_id` (`ON DELETE SET NULL` from `documents`), `resolved_document_title` and `last_rechecked_at` hold the result of a re-check. |
| `jobs` | one row per background job | `public_id` is `job_<ULID>`; when a job ends only the 20 newest finished rows of its kind are kept (`prune_finished`, same transaction). `kind` is `recheck_all` or `starter_questions`, `state` is `queued`, `running`, `succeeded` or `failed` (`CHECK`s). `done` and `total` hold progress, `payload` the input (JSONB), `result` the output once it succeeded, `error` fixed text, `runner_id` (nullable text, a uuid4 per process start) the API process that queued it. A partial unique index on `kind` where `state` is `queued` or `running` allows one active job per kind. |
| `starter_questions` | one starter question for a document | `question` is 1 to 300 characters (`CHECK`); `document_id` and `chunk_id` (the passage it was written from, never sent to clients) are `ON DELETE CASCADE`, so deleting a document deletes its questions. |
| `starter_question_runs` | one row per document the job processed or failed on | `document_id` is unique and `ON DELETE CASCADE`; `processed_at` (NULL until processed), `generated` (questions that survived parsing), `kept` (those that passed the retrieval check) and `failed_attempts` (0 to 3). A document is processed when `processed_at` is set: a success (`kept = 0` is a valid result) or the third failed attempt (then `generated` and `kept` are 0). A document with no row, or a row with `processed_at` NULL, is unprocessed. |
| `collections` | one row per named group of documents | `public_id` is `col_<ULID>`. `name` is trimmed, 1 to 100 characters (`CHECK`), unique on `lower(name)` (unique index). |
| `document_collections` | which documents are in which collections | Surrogate `id`, unique `(document_id, collection_id)`; `ON DELETE CASCADE` from both `documents` and `collections`. A document with no row is Unsorted; that is not stored. |
| `feedback` | at most one row per answer | `answer_id` is unique; `ON DELETE CASCADE` from `answers`. `rating` up or down, optional `reason` (down only) and `comment` (max 2000), enforced by `CHECK`s. |

The Unanswered list is still derived from `answers` and `feedback` on every call; `unanswered_questions` only adds each question's public id, its dismissal and its re-check result.

**Stored locally:** every question asked and every answer is kept until the
person deletes it (no expiry), so nobody should type real personal data into the chat.
A conversation's title is its first question (or a name the person typed),
so it carries the same text. Retention is decided (OQ-ANSWERS-001, closed): the data is kept
until the user deletes it, with the delete-everything action
([#191](https://github.com/AaronProbha18/Plumbline/issues/191), below). `unanswered_questions.key` (the normalised question) and
`dismissal_note` (free text) are stored text too and follow the same decision, as do collection names.
The exported candidates file holds the same text.

- Internal integer ids never leave the backend.
- `N` comes from `PLUMBLINE_EMBEDDING_DIM` **when the migration runs**,
  and is then fixed. Changing the embedding model means a new migration and
  re-ingesting every document, which the app now warns about when `documents.embedding_model` differs from the setting ([ADR 0002](../adr/0002-postgres-pgvector-default-store.md)).
- Schema changes are **new** Alembic revisions with hand-written SQL in
  `backend/migrations/versions/`. Never edit a revision that has been
  applied anywhere.
- Retrieval is an exact scan today. An HNSW index is a later migration,
  added when corpus size makes the scan slow.

`datamodel/` is a separate toolkit: a YAML description of Plumbline's schema that
checks and generates DDL and an explorer
([ADR 0004](../adr/0004-yaml-data-model.md),
[datamodel/README.md](https://github.com/AaronProbha18/Plumbline/blob/main/datamodel/README.md)). Alembic remains the
source of Plumbline's schema; `datamodel/models/plumbline/` mirrors it, and
the `plumbline-drift` CI job fails when the two differ. The toolkit never
reads `backend/` or touches Plumbline's database outside that job.

## Configuration

Every environment variable, with examples, is in the
[README](https://github.com/AaronProbha18/Plumbline/blob/main/README.md#quickstart-docker). Models are chosen as
`provider:model` strings. `infra/models.py` is the only module that imports
`litellm` (`litellm-core`, pinned with hashes; new releases wait 7 days, and CI
rejects known-compromised versions). It keeps `invoke(str | messages)` returning
`.content` and `.usage`, and `embed_query` / `embed_documents`, so callers don't
change. A `PROVIDERS` table holds everything provider-specific (LiteLLM prefix
per call kind, extra request parameters such as Ollama's `num_ctx`, required
environment variables, default `api_base`); the adapter never branches on a
provider name. The app's lifespan and the eval runner reject a provider outside
the table at startup ("unknown provider X; supported: ollama"). Ids keep the
`provider:model` form outside the adapter. Chat calls set `temperature` and the
context length explicitly, and LiteLLM uses its bundled price map
(`LITELLM_LOCAL_MODEL_COST_MAP=True`). Adding a provider changes the table, its
settings docs and a test, not code paths.

## How trust is produced

- **Citations:** an answer is kept only if it cites retrieved chunks. Each
  citation carries the document title and locator, and the UI shows the
  quoted text.
- **Abstention, three ways:** an empty index, a weak best match, or the
  model saying, or implying by not citing, that the sources don't cover
  the question.
- **Measurement:** the eval gates above, per connector, with a judge that
  is itself validated first. Details are in the
  [eval plan](https://github.com/AaronProbha18/Plumbline/blob/main/openspec/changes/archive/2026-11-26-rag-foundation/eval-plan.md).
