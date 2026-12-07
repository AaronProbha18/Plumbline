Issue: #144

Backend half of starter questions; the welcome screen is #147, which depends on this change.

## Why

The empty chat offers fixed prompts that ignore what was uploaded, and "Summarise the main points of my documents" is a question top-k retrieval answers badly. Questions written from each document's own passages, and checked against retrieval before they are stored, show a new user what they can ask without leading to a refusal.

## What Changes

- **Two tables** (Alembic 0009, mirrored in `datamodel/models/plumbline/domains/rag/tables/`):
  - `starter_questions`: a question, the document and chunk it was written from, `created_at`; deleted with the document.
  - `starter_question_runs`: one row per document the job processed or failed on (`processed_at`, `generated`, `kept`, `failed_attempts`); deleted with the document. A document is processed when `processed_at` is set; a document with no row, or a row that only counts failed attempts (`processed_at` NULL), is unprocessed.
- **Job kind `starter_questions`**: `jobs_kind_check` gains it, and `JobKind` (#131) with it; #131's drift test enforces the pair.
- **The sweep job**: for each unprocessed document, newest first, one chat-model call with up to 4 numbered passages (the first, then evenly spaced by `ordinal`) asks for up to 3 questions tagged with their passage. A question is dropped if its tag is not a number that was sent or it repeats a passage word for word; then it is kept only if retrieval over all documents (top `retrieval.DEFAULT_TOP_K`, the value the chat retrieves with) scores its top result at or above `PLUMBLINE_ABSTAIN_THRESHOLD` and returns its source chunk. After the model call and checks, outside any transaction, the kept questions and the run row are written in one short transaction per document. Both tables reference the document `ON DELETE CASCADE`. Before finishing, the job re-queries for unprocessed documents and continues until none remain, attempting each document at most once per job. Its result is `{documents, generated, kept}`; `documents` counts documents attempted, failed ones included.
- **Failure**: an unreachable model or embeddings server (a connection error or connection timeout) fails the job with the runner's fixed `job failed`, counts against no document, and documents already finished stay processed. Any other failure on one document, a read timeout included, is logged, counted in that document's `failed_attempts`, and the job moves on to the next document; after 3 failed attempts the document counts as processed and is skipped.
- **Submit**: the documents service submits the job after an ingest that created a document (upload and index-samples); a duplicate upload (`created: false`) submits nothing. The upload does not wait for it.
- **Endpoint** `GET /starter-questions?scope=col_...` (repeatable; none means all documents): up to three questions from different documents in scope, newest documents first, one picked at random per document on each call; each with the document's public id and title. Scope goes through `collections_service.resolve_scope`.
- **Docs**: architecture overview (flow and tables), the background-jobs spec's job list, and the privacy sentence (#136's privacy page if landed, otherwise a note on #136).

## Non-Goals

- The welcome screen (#147).
- Questions across documents; editing, pinning or hiding suggestions.
- A cutoff or a separate backfill job for documents indexed before this change. None is needed: the sweep picks every document with no run row, so the first sweep (started by the next upload that creates a document) gives an existing library its questions in the background, one document at a time, and never blocks anything. On a large existing library on a CPU machine that first sweep can take a while.
- Re-checking stored questions as the corpus grows (known limit, see design.md).
- Changing how answers are produced.

## Capabilities

### New

- `starter-questions`: generating, checking, storing and serving starter questions per document.

### Modified

- `background-jobs`: a second job kind.

## Risk

| Area | Yes/No | Note |
| --- | --- | --- |
| Answer quality (retrieval, ranking, chunking, embeddings, prompts, graph) | No | A new prompt writes suggestions, not answers; retrieval is only read. Triage decided no `answer-quality-change` label; the job's `kept/generated` share measures the prompt. |
| Connector / ingestion | Yes | The documents service submits a job after ingest; ingest itself is unchanged. |
| Auth / document ACLs | No | |
| Public API or stream contract | Yes (additive) | One new endpoint and response model; one new job kind value in `GET /jobs`. |
| Persistence / migration | Yes | Two new tables; `jobs_kind_check` widened. |
| New external dependency or service | No | Uses the configured chat model. With a hosted model, passages go to that provider, as answering already does. |

## Impact

`backend/migrations/versions/0009_*.py`; `datamodel/models/plumbline/domains/rag/tables/{starter_questions,starter_question_runs,jobs}.yaml`; new `backend/src/plumbline/features/starter_questions/` (`repo`, `service`, `schemas`, `routes`); `features/documents/service.py` and `routes.py` (submit); `features/jobs/schemas.py`; `api/app.py` (router and handler); tests including `test_response_bytes.py` and `tests/fixtures/openapi.json`; `docs/architecture/overview.md`.
