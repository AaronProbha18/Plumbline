## Context

- `chunks` has `ordinal` (`UNIQUE (document_id, ordinal)`); `retrieval.retrieve(conn, embeddings, question, top_k=DEFAULT_TOP_K, collection_ids=None)` returns `RetrievedChunk`s with the internal `chunk_id`.
- `graph.build_graph` retrieves top `retrieval.DEFAULT_TOP_K` (5); the chat abstains when the top score is below `settings.abstain_threshold`.
- `infra/jobs.py` `InProcessJobRunner`: one active job per kind (partial unique index), handlers `(conn, payload, progress)`, fixed error `job failed`. Features reach it through `core.protocols.JobRunner`, as `unanswered.service.start_recheck_all` does.
- `IngestResult.created` is false when the content hash already existed.

## Decisions

### Processed state in its own table

`starter_question_runs (document_id UNIQUE -> documents ON DELETE CASCADE, processed_at NULL, generated 0, kept 0, failed_attempts 0)`. Not a column on `documents`: the job must never change the document.

**Processed means `processed_at IS NOT NULL`**, not "has a row". A failing document needs a row to hold `failed_attempts`, so a row alone no longer says processed:

| Row | Meaning | Sweep picks it? |
| --- | --- | --- |
| none | never tried | yes |
| `processed_at` NULL, `failed_attempts` 1 or 2 | failed, retryable | yes |
| `processed_at` set, from a success | processed (`kept` may be 0, so it is never sent again) | no |
| `processed_at` set, `failed_attempts` 3, `generated` 0, `kept` 0 | gave up after three failed attempts | no |

A success keeps the `failed_attempts` of earlier failures. Two CHECKs keep rows coherent: `failed_attempts BETWEEN 0 AND 3`, and `processed_at IS NOT NULL OR failed_attempts < 3` (the third failure must set `processed_at`). Everything that reads "processed" (the sweep, the remaining count behind `progress`) filters on `processed_at`.

- **Alternative**: "documents without questions". Never empties for a document whose questions all fail the check, so it would cost a model call on every upload, forever.

### One call per document, numbered passages

Up to 4 passages: ordinal 0, then evenly spaced (`i * n // 4` for i = 1..3, deduplicated). The prompt numbers them `[1]..[k]` and asks for up to 3 questions, one per line, each ending with its passage tag, using the document's own terms, each answerable from that one passage. The parser is a pure function:

```python
def parse_questions(reply: str, passages: list[str]) -> list[tuple[int, str]]:
    """(passage index, question) pairs; drops lines without exactly one tag, tags not in
    1..len(passages), empty or over-long questions, and questions found word for word in a passage."""
```

The prompt asks for the tag at the end, but the parser accepts it at the start (`[1] question`) or the end (`question [1]`), after an optional bullet or `1.` / `1)` numbering: small models write the leading form, and either is unambiguous. A line must hold exactly one tag, at one end; a line with two tags or a tag in the middle is dropped. The tag is untrusted model output: a number outside what was sent, or a question that is a copied passage, is dropped before the retrieval check. At most 3 are kept per document. When a document's reply parses to zero questions (an empty reply included), `process_document` logs one warning with the reply length, the non-empty line count and the count dropped by each rule (`no_tag`, `out_of_range`, `empty`, `too_long`, `copied`, `duplicate`; `parse_questions` fills an optional `Counter`), never the reply text, which quotes the user's documents.

- **Alternative**: one call per passage: 4x the calls for little gain.

### The retrieval check, once, against all documents

A question is kept only if `retrieve(conn, embeddings, q, top_k)` (no scope, `top_k` = `retrieval.DEFAULT_TOP_K`, the one value answering, `retrieve` and the eval runner default to; `create_app()` injects it into the sweep next to the retriever, so `starter_questions/service.py` imports neither `graph` nor `retrieval`) has a top score `>= abstain_threshold` and contains the source `chunk_id`. No second model call.

**Why one check is enough:** all documents is the hardest scope. A collection scope only removes competing passages, so a question whose source chunk is in the top 5 over all documents is still in the top 5 over any collection that contains its document, with the same top-or-better score. So a question that passes once passes for every scope it can be served in.

**Known limit, a short race:** a document committed after the sweep's last query but before the runner marks the job finished gets the still-active job back from `submit` (one active job per kind), so it waits for the next upload or samples call. The window is the time between that last query and the job's final update. Closing it needs a re-queue in the runner (one more sweep when a submit arrives during a job's last step), which changes `infra/jobs.py` for every job kind and is out of scope here. A cheaper mitigation that leaves the runner alone, submitting the sweep once at app start so a stuck document is picked up at the next restart, is the follow-up #156.

**Known limit:** later uploads can push a source chunk out of the top 5. Stored questions are not re-checked; a later backfill can re-run the check.

### The sweep and its race

```
loop:
  doc = newest unprocessed document not yet attempted in this sweep (created_at DESC, id DESC), or stop
  outside any transaction: passages -> model -> parse -> retrieval checks
  one short transaction: insert kept questions + run row (success)
  or, on a failure: one short transaction that counts it in failed_attempts
```

The model call can take a minute or more on a CPU machine, so it never holds a transaction or a pooled connection's transaction open. A failure before the final write stores no questions.

**Failures.** One failing document does not fail the job. The sweep logs it with its stack trace (`log.exception`; never in the job's result or error), adds 1 to the document's `failed_attempts` (an upsert; the third failure also sets `processed_at`, with `generated` and `kept` 0, so the document counts as processed and is skipped from then on), and moves on. Attempts 1 and 2 leave it unprocessed, so the next sweep retries it. **One attempt per document per sweep**: the sweep keeps the ids it has attempted and the "newest unprocessed" query leaves them out, so a document that just failed does not come back at the top and burn its attempts inside one job. A document uploaded mid-run is not in that list, so it is still picked up.

**The server being unreachable stops the job instead**: every document would fail the same way, and none should burn an attempt. The sweep re-raises `ConnectionError`, `httpx.ConnectError` and `httpx.ConnectTimeout`. Observed with the real stack on a closed port: the chat model raises `httpx.ConnectError` (caused by `ConnectionRefusedError`; it is not a builtin `ConnectionError`), and the embeddings client raises a builtin `ConnectionError` caused by `httpx.ConnectError`, so both families are needed. The runner marks the job `failed` with `job failed`, and no `failed_attempts` changes. A `httpx.ReadTimeout` is different: the server answered, too slowly for this document, so it counts against that document like any other error (else a document too slow for a CPU machine would stop every job forever, and after 3 attempts it is skipped). The other `httpx.TransportError` subclasses (`ReadError`, `WriteError`, `RemoteProtocolError`, `WriteTimeout`, `PoolTimeout`) are not builtin `ConnectionError`s either and count against the document; a raw `ConnectionResetError` is a builtin `ConnectionError` and stops the job. Any other exception counts against the document.

Documents indexed before this change have no run row either, so the first sweep processes them too (a backfill, in the background, one document at a time; on a large library on a CPU machine it can take a while). No cutoff is applied.

The loop re-queries after each document, so a document uploaded while the job runs (whose submit returned the running job, #101) is picked up before the job finishes. An unreachable model propagates (above). `progress(done, total)` reports documents done of documents seen so far; a failed document counts as done. Result: `{"documents": n, "generated": g, "kept": k}`, where `documents` counts documents attempted in this sweep, failed ones included, and a failed document adds 0 to `generated` and `kept`. No `failed` count is added: the result stays as it is.

The handler is built in `api/app.py` like `_recheck_all_handler`, with the chat model and embeddings from settings.

### Submitting

`documents.service.upload` and `index_samples` take the `JobRunner` and call `runner.submit("starter_questions", {})` when at least one ingest returned `created: True`. The routes get the runner from `api.deps.get_job_runner`. The submit is after ingest commits, so the job sees the document. A `submit` that raises is logged and swallowed: the upload still succeeds and returns `created: true`. This is safe because of the processed state: the document stays unprocessed (no run row), so the next sweep (started by any later upload) picks it up. Failing the upload instead would make a client retry return `created: false`, which submits nothing, so the document would wait for an unrelated upload all the same.

### Serving

`GET /starter-questions` with repeatable `scope` query params. `resolve_scope` gives collection pks (or None for all). Query: for documents in scope that have questions, newest first, take up to 3 documents and one random question each (`DISTINCT ON (document_id) ... ORDER BY document_id, random()`, then order by the document's `created_at DESC` and limit 3).

```json
{"questions": [{"question": "...", "document_id": "doc_...", "document_title": "..."}]}
```

Public ids only; no chunk ids. Unknown collection ids are dropped by `resolve_scope`, so a scope of only unknown ids returns an empty list.

### Safe text

Questions are model output stored as text; they go out as data, never as error text. The job's only error text is the runner's fixed `job failed`. A test asserts neither contains a path or traceback (`core.errors.INTERNALS`).

## Risks

- Model cost: one call per new document, once. Bounded by the processed table.
- A question can name people or details from the document, as answers can. Stored locally with the document and deleted with it.
