## Context

`retrieval.retrieve` runs exact cosine top-k over all `chunks` joined to `documents`. `build_graph` routes to abstain when the top score is under the threshold. `POST /chat` takes `messages` and `conversation_id`, runs the graph, records the answer, and streams `delta`/`citations`/`abstain`/`done`. #71 adds `collections` and `document_collections`. Migrations run to `0006` after #71.

## Decisions

### Filter inside the retrieval query

- **Choice**: `retrieve(conn, embeddings, question, top_k, collection_ids: list[int] | None = None)`. When given, add `WHERE c.document_id IN (SELECT document_id FROM document_collections WHERE collection_id = ANY(%s))` before `ORDER BY ... LIMIT`.
- **Alternatives**: Over-fetch and filter in Python (rejected: a scoped search could come back empty or short, which the issue forbids).
- **Why**: Ranking only sees in-scope chunks. With `None` the SQL text is unchanged, so All documents behaves exactly as today.
- **ADR**: none (local to this change)

### Scope in the request, saved on the conversation (triage decision)

- **Choice**: `ChatRequest.scope: list[str] | None` (public `col_` ids). The API resolves ids to `(id, public_id, name)`, drops unknown ones, and passes the integer ids to the retriever. The recorder writes the resolved `[{id, name}]` to `answers.scope` and sets `conversations.scope` to the same value on each turn. Conversation reads return `scope`, and the client restores it when a saved chat is opened.
- **Why**: The client owns the current choice; the server keeps a copy for reload and history.

### Copied scope on answers

- **Choice**: `answers.scope jsonb`, null = All documents, copied at answer time like citations.
- **Why**: Renaming or deleting a collection later does not change history.

### Empty scope

- **Choice**: If the resolved scope is non-null but its collections hold no documents (deleted or emptied), stream `scope_empty` `{"message": "The selected collections have no documents."}` and `done` without running the graph or recording anything.
- **Why**: Acceptance criterion 4 asks for an explicit message instead of a silent refusal; nothing was asked of the model, so nothing is recorded.

### Scoped refusal wording

- **Choice**: The API replaces the abstain message with "I can't answer that from <names>." when scoped (names joined with ", "). The graph and threshold are unchanged.

### Scoped refusals off the Unanswered list (triage decision a)

- **Choice**: `unanswered` events exclude `a.abstained AND a.scope IS NOT NULL`. Thumbs-down on a scoped answer still counts: the answer was given and judged wrong.
- **Why**: A refusal inside one collection is not evidence of a missing document; #60 and #61 keep their All-documents assumption.

### Search all documents instead (triage decision)

- **Choice**: The client sends the same question as a new turn with `scope: null` for that request only; the chat's selected scope is unchanged.

## Interfaces

```python
class ChatRequest(BaseModel):
    messages: list[Message]
    conversation_id: str | None = None
    scope: list[str] | None = None  # col_ public ids; None or [] = All documents

# new stream event
# event: scope_empty
# data: {"message": "The selected collections have no documents."}

# answers and conversations reads gain:
# "scope": [{"id": "col_...", "name": "HR Policies"}] | null
```

## Data

```sql
ALTER TABLE answers ADD COLUMN scope jsonb;
ALTER TABLE conversations ADD COLUMN scope jsonb;
```

Migration `0007`; `answers.yaml` and `conversations.yaml` list the column (ADR 0004).

## Risks / Open Questions

- Verified against merged #71 (`0006_collections.py`, `collections.py`): `collections(id, public_id, name)` and `document_collections(document_id, collection_id)` match; public ids use the `col_` prefix. No SQL changes needed.
- The stored scope names are user-typed collection names; they share OQ-ANSWERS-001's free-text classification.
