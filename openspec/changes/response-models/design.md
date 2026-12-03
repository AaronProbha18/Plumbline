## Context

On `main` after #98 and #101: 17 routes return JSON dicts (`list[dict]` or `dict`), 8 return 204, `POST /chat` streams SSE. FastAPI renders a returned dict with `jsonable_encoder` then `JSONResponse` (`json.dumps(..., ensure_ascii=False, allow_nan=False, indent=None, separators=(",", ":"))`). Checked in triage with FastAPI 0.163.1 and Pydantic 2.14.3: a UTC `datetime` renders as `...+00:00` through `jsonable_encoder` but `...Z` through a Pydantic model, and an int in a `float` field renders as `1.0`.

**Correction found in task 1.2 (FastAPI 0.163.1, Pydantic 2.14.3):** the old routes are annotated `-> dict` / `-> list[dict]`, and FastAPI infers a response model from that annotation, so they already serialize through Pydantic with `dump_json`, not `jsonable_encoder`. Only an unannotated route (or `response_model=None`) uses `jsonable_encoder`. Raw datetimes (documents list, unanswered items, job status) therefore go out as `...Z` today, while conversations' `updated_at`, which the service formats with `.isoformat()`, goes out as `+00:00`. The API is inconsistent today; this change keeps both, because bytes must not change (follow-up issue to unify). Consequences: raw datetime fields are plain `datetime`; `IsoDatetime` is used only for conversations' `updated_at`, the one field where the service hands over a string; the byte test renders the expected bytes with `pydantic_core.to_json`, not `jsonable_encoder`. `tests/test_openapi_contract.py` compares the generated document with `tests/fixtures/openapi.json`.

## Decisions

### `IsoDatetime` (triage decision 1)

- In `core` (a new `core/types.py`, or beside the existing modules; no I/O):
  `IsoDatetime = Annotated[datetime, PlainSerializer(lambda v: v.isoformat(), return_type=str, when_used="json")]`.
- **Task 1.1 result:** in serialization mode (the schema FastAPI uses for responses) the `format: date-time` is lost, so `WithJsonSchema({"type": "string", "format": "date-time"})` is added to the type. Use it only for a value the service already formats as an ISO string; a raw datetime stays `datetime`.

### Numbers, optional keys, order (triage decisions 2, 3, 4)

- `int | float` where a value may be either (quality metrics, threshold); `int` for counts.
- Every field a service may omit is `T | None = None` (or a default), and the route sets `response_model_exclude_unset=True`, so absent stays absent and a real `None` stays `null`.
- Fields are declared in the service dict's key order.
- `/quality`: `Annotated[NotMeasured | Measured, Field(discriminator="state")]` with `state: Literal["not_measured"]` / `Literal["measured"]`.

### Byte-identity test (triage decision 5)

- `tests/test_response_bytes.py`, on the test database with seeded data and faked models/graph where needed. For each case: call the route through `TestClient`, call the service with the same inputs to get the dict, render it as the old route did (`pydantic_core.to_json(d)`; see the correction in Context), and assert the bytes are equal. Mutating routes cannot be called twice, so a spy on the service function records the dict the route received.
- **Every shape variant, not just every route**: re-check resolved and still open; quality measured and not measured; job queued, running, succeeded and failed; a document with and without collections; collections list empty and non-empty; a conversation with and without scope; unanswered items with and without a dismissal; upload created (201) and duplicate (200); samples with indexed and failed entries; model status available and unavailable; recheck-all new (202) and existing (200).
- **Committed first, green on today's dict routes**: this proves the test's rendering matches what FastAPI sends before any model exists. Each later feature-group commit keeps it green.
- It is also the only guard against a model silently dropping a key it does not declare.

### Additions-only OpenAPI test (triage decision 7)

- Before regenerating, copy today's fixture to `tests/fixtures/openapi.before-109.json`.
- New test: for every path and method in the snapshot, the operation in the current fixture equals the snapshot's once the `content` of each 2xx response is removed. A second test pins the old `components/schemas`: every schema in the snapshot exists unchanged in the current fixture (new schemas may be added). Paths, parameters, request bodies, status codes and error responses therefore cannot change unnoticed. New routes added later do not break it; a deliberate change to an existing route updates the snapshot in that PR.
- `tests/fixtures/openapi.json` is regenerated in each group commit (2.1-2.3), because the existing contract test fails as soon as one route has a model; the final file equals a single regeneration. The snapshot is taken from git at the commit before any model.

### Criterion 1 rewritten (triage decision 6)

- "Every route with a JSON success response references a named response model." A test walks the generated document: every 200/201/202 `application/json` response has a `$ref` (or a `oneOf`/array of `$ref`s); the exempt list is exactly the 8 routes that return 204 and `POST /chat`.

### Where models live (triage decision 8)

- Each feature's `schemas.py`; `features/system/schemas.py` gains `HealthResponse` and `ModelStatus`. Routes keep `-> dict` / `-> list[dict]` annotations; services keep returning dicts.

### ADR and guide (triage decision 9)

- Remove ADR 0005's "Temporary exception" paragraph (lines 57-60); "`schemas.py` holds the request and response models". Backend guide: `IsoDatetime`, `int | float`, optional-with-default plus `exclude_unset`, field order, and that a model drops undeclared keys (the byte test guards it).

## Interfaces

```python
# core
IsoDatetime = Annotated[datetime, PlainSerializer(lambda v: v.isoformat(),
                                                  return_type=str, when_used="json")]
```

## Data

none

## Risks / Open Questions

- None open. Follow-ups: one timestamp format for the whole API (check what the frontend parses; update the byte test in the same PR; probably removes `IsoDatetime`), and `Literal` for the closed sets together with their database CHECK constraints.
