## Context

`build_graph`'s `generate` makes one model call, and a second for the corrective retry. Chat runs the graph to completion and then streams `delta`, `citations` and `done` (`features/chat/service.py`). The answer row is written by the recorder (`features/feedback/repo.py`). After #112 each `llm.invoke` returns `.content` and `.usage`, and Ollama is the only supported provider. The last migration on `main` is 0011; #200's branch holds 0012.

## Decisions

### D1. The graph records calls; the service adds the model

`generate` appends one entry per `llm.invoke` to a `calls` list in its result: `prompt_tokens`, `completion_tokens` (from `.usage`; null when absent), `ms`, `sources` (the number of chunks in the prompt) and `reason`. The chat service adds `model` (the configured id).

- Rejected: a metering wrapper outside the graph (as the eval does in #113). It sees calls but not why the retry ran, and the issue wants the reason per call.
- Rejected: the graph adding the model id. It would need settings; the graph stays model-agnostic.

Reasons, from the existing verdict: first call `answered`, `not_in_sources` (`abstain`), `retry_no_citation`, `retry_no_text`; the retry call `answered` or `abstained`. Display text: "answered", "not in sources", "no citation, retried", "no text, retried", "still no citation, abstained".

### D2. Requests unchanged, proved

A recording fake model captures every `invoke` argument. A fixture holds the requests `main`'s graph sends for a fixed set of inputs (answered, retried then answered, retried then abstained, `NOT_IN_SOURCES`), captured after merging `main` with #112, before the graph is edited (task 1.1). The test asserts the branch sends byte-identical requests (prompt strings, message lists, call count) and takes the same retry decisions.

### D3. No cost recorded

After #112 every model is local, so a cost field could only ever hold "none". Usage holds tokens, ms, sources, reason and model per call; the chip shows "local, no cost" as fixed text. Hosted-provider support adds a cost field to the jsonb (old rows without it read as local) and fills it with #113's `token_prices`, the same function as the eval.

### D4. Storage

`answers.usage jsonb NULL`. Null: saved before this change (no chip). `[]`: no model call (refusal at the retrieval threshold). Totals are computed on read in the UI. The revision takes the next free number; if #200's 0012 lands first, this one becomes 0013 with `down_revision` updated (rebase only on conflict).

### D5. Stream and restore

`done` gains `usage: list[Call]`; `[]` when no model was called. Aborted answers (`error`) carry none. The conversation turn gains `usage: list[Call] | null`. No question, answer or document text in it.

### D6. UI

`UsageChip` under `Citations`: a `<button aria-expanded aria-controls>`, panel in the flow below it (covers nothing), `role="region"` with a label so it is announced. Preference stored like `shell/collapsed.ts` (a getter for `localStorage`; unavailable -> collapsed). Null token fields are hidden, never 0; time and model still show. "local, no cost" is fixed text.

## Interfaces

```python
class Call(TypedDict):
    model: str
    prompt_tokens: int | None
    completion_tokens: int | None
    ms: int
    sources: int
    reason: Literal["answered", "not_in_sources", "retry_no_citation", "retry_no_text", "abstained"]
```

```ts
// done event
{ answer_id: string | null, conversation_id: string | null, usage: Call[] }
```

## Data

```sql
ALTER TABLE answers ADD COLUMN usage jsonb;  -- nullable, no default, no backfill
```

## Risks / Open Questions

- #112's `.usage` field names are confirmed when it lands.
- Migration number shared with #200 (D4).
- #203 adds hosted providers. Whichever of #116 and #203 lands second makes the chip say "cost not shown" when the call's recorded model is hosted, never "local, no cost". Hosted or local comes from each call's recorded `model` (its provider looked up in #203's provider table when the usage is served), not from the current setting, so an old local answer stays "local, no cost" after switching to a hosted model, and the other way round. Cost display comes with its own follow-up issue.
- #200 also changes the chat service (the left-out count on filtered abstentions) and its `done` event. Whichever lands second merges the `done` fields of both.
