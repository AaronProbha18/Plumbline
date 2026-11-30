## Context

`unanswered_questions` (#60) holds one row per normalised question with its `uq_` id and dismissal. `GET /unanswered` derives groups from `answers LEFT JOIN feedback` and joins that table. `POST /chat` runs `build_graph(retriever, llm, threshold).invoke({"question": q})`, then records the answer through the recorder. Each citation in the result carries `document_id` (public `doc_…`), `title`, `filename` and `locator` (`retrieval.py`, `graph.py`).

## Decisions

### Resolution state on the existing table (triage decision)

- **Choice**: Add `resolved_at`, `resolved_document_id`, `resolved_document_title`, `last_rechecked_at` to `unanswered_questions`.
- **Alternatives**: A separate `unanswered_resolutions` table (rejected: same key, one row per question, no history needed).
- **ADR**: none (local to this change)

### Resolving document = first citation (triage decision)

- **Choice**: Store the first citation's document (resolved from its public id to `documents.id`) and copy its title. `ON DELETE SET NULL` on the FK; the copied title stays.
- **Why**: Deleting the document does not bring the question back (acceptance criterion 6), and the row can still say which document resolved it.

### Re-check without recording

- **Choice**: `unanswered.recheck(conn, public_id, retriever, llm, threshold)` invokes the same `build_graph` and never calls the recorder. It uses the latest question text of the group.
- **Why**: No answer, conversation or turn rows; the ask count, derived from `answers`, does not change.

### Client-driven Re-check all (triage decision)

- **Choice**: The page loops over open rows, awaiting one `POST .../recheck` at a time, announcing progress in a live region. Leaving the page aborts the loop.
- **Alternatives**: A server background job (rejected: needs a job store and status polling).
- **Note**: On a local model, chat requests queue behind a running re-check. Accepted at triage; documented in the guide.

### Errors (triage decision)

- **Choice**: Any exception from the graph returns 503 `{"detail": "Re-check failed"}` and writes nothing, so the mark stays. The page shows an error on that row and continues.

### Mark and visibility in the list query

- **Choice**: `may_be_answered = (SELECT max(created_at) FROM documents) > greatest(group last event, last_rechecked_at)`. A group is listed when not dismissed and (`resolved_at IS NULL` or its last event `> resolved_at`).
- **Why**: Derived, no extra writes on upload; sample documents count because they are ordinary `documents` rows.

## Interfaces

```python
# POST /unanswered/{id}/recheck
# 200 {"resolved": true, "document_title": "Leave policy"}
# 200 {"resolved": false}
# 404 {"detail": "Not found"}     unknown or dismissed id
# 503 {"detail": "Re-check failed"}

# GET /unanswered items gain:
{"may_be_answered": bool}
```

## Data

```sql
ALTER TABLE unanswered_questions
  ADD COLUMN resolved_at timestamptz,
  ADD COLUMN resolved_document_id bigint REFERENCES documents(id) ON DELETE SET NULL,
  ADD COLUMN resolved_document_title text,
  ADD COLUMN last_rechecked_at timestamptz;
```

Migration `0005`; `unanswered_questions.yaml` lists the four columns (ADR 0004).

## Risks / Open Questions

- Dismissed questions are not re-checked (non-goal): the route returns 404 for a dismissed id.
- A resolved question that is asked again and fails reappears with its full count; its old resolution fields stay until the next successful re-check overwrites them.
