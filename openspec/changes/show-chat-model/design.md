## Context

`/health` returns `{"status": "ok"}` and has no frontend caller. The chat model id is read from `PLUMBLINE_LLM` in `models.py`, and `/quality` already echoes it as configuration next to the measured results.

## Decisions

### Expose the model on `/health`

- **Choice**: Add `chat_model: str | null` to `/health`, read from `PLUMBLINE_LLM` at request time.
- **Alternatives**: Read it from `/quality`, which is rejected because that route is about the eval report and its configured-vs-measured split would confuse the footer. A new `/config` route, rejected as a second endpoint for one field.
- **Why**: The issue names `/health`. It is cheap, already public, and the field is additive.
- **ADR**: none (local to this change)

### Empty means null

- **Choice**: An unset or empty `PLUMBLINE_LLM` returns `null`, never `""`.
- **Alternatives**: Returning `""`, rejected because the frontend would need a second "empty" check.
- **Why**: There is one absent value, so the footer has one rule.

### Footer failure is silent

- **Choice**: If `/health` fails or `chat_model` is null, the footer renders no model text and logs nothing to the user.
- **Why**: Acceptance criterion 2: "shows nothing in its place and no error".

## Interfaces

```python
@app.get("/health")
def health() -> dict[str, str | None]:
    return {"status": "ok", "chat_model": os.environ.get("PLUMBLINE_LLM") or None}
```

```ts
// GET /health
type Health = { status: 'ok'; chat_model: string | null }
```

## Data

none

## Risks / Open Questions

- The id is shown as configured (for example `anthropic:claude-...`), with no friendly name mapping. That is enough for the issue; add a mapping later if asked.
- There is no footer element today; the Docs link sits at the bottom (`mt-auto`). The model line goes under it and is hidden in the collapsed sidebar, where there is no room for text.
