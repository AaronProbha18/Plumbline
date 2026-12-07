## Context

- `chunks` has `ordinal` (`UNIQUE (document_id, ordinal)`); `retrieval.retrieve(conn, embeddings, question, top_k=5, collection_ids=None)` returns `RetrievedChunk`s with the internal `chunk_id`.
- `graph.build_graph` retrieves top 5; the chat abstains when the top score is below `settings.abstain_threshold`.
- `infra/jobs.py` `InProcessJobRunner`: one active job per kind (partial unique index), handlers `(conn, payload, progress)`, fixed error `job failed`. Features reach it through `core.protocols.JobRunner`, as `unanswered.service.start_recheck_all` does.
- `IngestResult.created` is false when the content hash already existed.

## Decisions

### Processed state in its own table

`starter_question_runs (document_id PK -> documents ON DELETE CASCADE, processed_at, generated, kept)`. Not a column on `documents`: the job must never change the document. The sweep selects documents with no run row. A document with zero kept questions has a row, so it is never sent to the model again; a document whose processing failed has none, so the next sweep retries it.

- **Alternative**: "documents without questions". Never empties for a document whose questions all fail the check, so it would cost a model call on every upload, forever.

### One call per document, numbered passages

Up to 4 passages: ordinal 0, then evenly spaced (`i * n // 4` for i = 1..3, deduplicated). The prompt numbers them `[1]..[k]` and asks for up to 3 questions, one per line, each ending with its passage tag, using the document's own terms, each answerable from that one passage. The parser is a pure function:

```python
def parse_questions(reply: str, passages: list[str]) -> list[tuple[int, str]]:
    """(passage index, question) pairs; drops lines without exactly one tag, tags not in
    1..len(passages), empty or over-long questions, and questions found word for word in a passage."""
```

The prompt asks for the tag at the end, but the parser accepts it at the start (`[1] question`) or the end (`question [1]`), after an optional bullet or `1.` / `1)` numbering: small models write the leading form, and either is unambiguous. A line must hold exactly one tag, at one end; a line with two tags or a tag in the middle is dropped. The tag is untrusted model output: a number outside what was sent, or a question that is a copied passage, is dropped before the retrieval check. At most 3 are kept per document.

- **Alternative**: one call per passage: 4x the calls for little gain.

### The retrieval check, once, against all documents

A question is kept only if `retrieve(conn, embeddings, q, top_k)` (no scope, `top_k` = `graph.DEFAULT_TOP_K`, the value answering uses; `create_app()` injects it into the sweep next to the retriever, so `starter_questions/service.py` imports neither `graph` nor `retrieval`) has a top score `>= abstain_threshold` and contains the source `chunk_id`. No second model call.

**Why one check is enough:** all documents is the hardest scope. A collection scope only removes competing passages, so a question whose source chunk is in the top 5 over all documents is still in the top 5 over any collection that contains its document, with the same top-or-better score. So a question that passes once passes for every scope it can be served in.

**Known limit:** later uploads can push a source chunk out of the top 5. Stored questions are not re-checked; a later backfill can re-run the check.

### The sweep and its race

```
loop:
  doc = newest unprocessed document (created_at DESC, id DESC), or stop
  outside any transaction: passages -> model -> parse -> retrieval checks
  one short transaction: insert kept questions + run row
```

The model call can take a minute or more on a CPU machine, so it never holds a transaction or a pooled connection's transaction open. A failure before the final write stores nothing, so the document stays unprocessed and the next sweep retries it.

Documents indexed before this change have no run row either, so the first sweep processes them too (a backfill, in the background, one document at a time; on a large library on a CPU machine it can take a while). No cutoff is applied.

The loop re-queries after each document, so a document uploaded while the job runs (whose submit returned the running job, #101) is picked up before the job finishes. A model error propagates: the runner marks the job `failed` with `job failed`, and the current document has no run row. `progress(done, total)` reports documents done of documents seen so far. Result: `{"documents": n, "generated": g, "kept": k}`.

The handler is built in `api/app.py` like `_recheck_all_handler`, with the chat model and embeddings from settings.

### Submitting

`documents.service.upload` and `index_samples` take the `JobRunner` and call `runner.submit("starter_questions", {})` when at least one ingest returned `created: True`. The routes get the runner from `api.deps.get_job_runner`. The submit is after ingest commits, so the job sees the document. A `submit` that raises is logged and swallowed: the upload still succeeds and returns `created: true`. This is safe because of the processed state: the document stays without a run row, so the next sweep (started by any later upload) picks it up. Failing the upload instead would make a client retry return `created: false`, which submits nothing, so the document would wait for an unrelated upload all the same.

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
