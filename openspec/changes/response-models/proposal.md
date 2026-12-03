Issue: #109

Follows ADR 0005 and its "Temporary exception" for response models, which this change removes. #98, the last feature package, is merged.

## Why

Routes return plain dicts, so response bodies are undocumented in the OpenAPI schema and nothing enforces their shape.

## What Changes

- **`core`**: `IsoDatetime = Annotated[datetime, PlainSerializer(lambda v: v.isoformat(), return_type=str, when_used="json"), WithJsonSchema({"type": "string", "format": "date-time"})]`; `WithJsonSchema` restores `format: date-time`, which the serializer drops from the response schema. JSON output is `isoformat()` (`+00:00`); `model_dump()` in Python mode still returns a `datetime`. Used only for conversations' `updated_at`, the one field whose service value is already a string. Task 1.2 found that today's `-> dict` routes serialize through Pydantic (`Z`), so raw datetimes stay plain `datetime` and bodies stay byte-identical; the resulting `Z` vs `+00:00` inconsistency is left for a follow-up issue.
- **Response models** in each feature's `schemas.py` for the **17 JSON routes** (collections 3, conversations 3, documents 3, unanswered 3, jobs 1, quality 2, system 2):
  - raw datetimes are plain `datetime` (`Z`), conversations' `updated_at` is `IsoDatetime` (`+00:00`); numbers that may be either are `int | float` (an int stays `1`, not `1.0`); counts are `int`;
  - every field a service may leave out is optional with a default;
  - fields are declared in the service dicts' key order;
  - `/quality` is a union discriminated by `state` (`not_measured` | `measured`).
- **Routes** declare `response_model=...` with `response_model_exclude_unset=True`, so only the keys the service set are emitted and real `null`s stay. Services still return dicts.
- **Exempt** (no JSON body): the 8 routes that return 204, and the SSE `POST /chat`.
- **Byte-identity test** (`tests/test_response_bytes.py`, permanent): for every JSON route and every shape variant, the response `content` equals the service's dict rendered as the old dict route rendered it (`pydantic_core.to_json`). Committed first, green on today's code.
- **OpenAPI fixture** regenerated per group so each commit stays green. Two tests prove additions only: every operation in the pre-change snapshot equals the new one once the `content` of its 2xx responses is removed, and every old `components/schemas` entry exists unchanged in the new file.
- **ADR 0005**: the "Temporary exception" paragraph is removed; "`schemas.py` holds the request and response models"; the guide notes `IsoDatetime`, `int | float`, `exclude_unset` and field order.

**Rewritten acceptance criterion** (replacing "every route"): GIVEN every route with a JSON success response, WHEN the OpenAPI document is generated, THEN that response references a named response model. The 204 routes and the SSE `/chat` are exempt.

## Non-Goals

- Changing any response body; error bodies (the error map defines them); documenting the SSE stream in OpenAPI; services returning model instances.

## Capabilities

### New

- none

### Modified

- none (bodies are byte-identical; OpenAPI only gains schemas; archived with `--skip-specs`)

## Risk

| Area | Yes/No | Note |
| --- | --- | --- |
| Answer quality (retrieval, ranking, chunking, embeddings, prompts, graph) | No | |
| Connector / ingestion | No | |
| Auth / document ACLs | No | |
| Public API or stream contract | Yes (additive) | OpenAPI gains component schemas and response references; paths, parameters, status codes and error responses unchanged (tested). Bodies byte-identical (tested). A response model drops undeclared keys silently; the byte test is what catches that. |
| Persistence / migration | No | |
| New external dependency or service | No | |

## Impact

`backend/src/plumbline/core/` (the `IsoDatetime` type), every `features/*/schemas.py` and `routes.py` with JSON routes; `tests/test_response_bytes.py`, `tests/test_openapi_contract.py`, `tests/fixtures/openapi.json`, `tests/fixtures/openapi.before-109.json`; `docs/adr/0005-backend-feature-packages.md`, `docs/guides/backend-development-guide.md`.
