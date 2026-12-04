## Context

#109 found that routes annotated `-> dict` serialize through Pydantic, which writes a UTC `datetime` as `Z`. Two fields reach the wire as text instead: conversations' `updated_at` (`row.updated_at.isoformat()` in the service) and quality's `run_at` (the summary's `started_at`, written by `evals/runner.py` with `.isoformat()`). Both end in `+00:00`.

Frontend check (triage): `created_at`, `last_asked_at`, `dismissed_at` and `run_at` are read with `new Date(...)`, which accepts `Z` and `+00:00`; `updated_at` is typed but never parsed. No frontend change.

## Decisions

### `Z`, not `+00:00`

- **Choice**: UTC with `Z` everywhere.
- **Why**: Pydantic already writes it for every raw `datetime` field, so two fields change instead of all of them.
- **Alternative**: `+00:00` everywhere needs a serializer on every timestamp field.

### Conversations: return the `datetime`

`_summary` returns `row.updated_at`; `ConversationSummaryResponse.updated_at` becomes `datetime`. `IsoDatetime` then has no user; delete it and `tests/test_core_types.py`. Plain `datetime` emits `format: date-time` in the schema, which `IsoDatetime` added by hand, so the OpenAPI fixture should not change.

### Quality: normalize the stored text, keep its digits

A helper in `features/quality/service.py`:

```python
def _utc_z(text: str) -> str:
    """`text` in UTC with `Z`, fraction digits as written; unparsable or naive -> as stored."""
```

- Parse with `datetime.fromisoformat`. `ValueError`, or `utcoffset()` is `None`: return `text` unchanged.
- Zero offset: replace the trailing offset (`+00:00`, `-00:00`, `Z`) with `Z`. The rest of the text stays as written, so `.123+00:00` gives `.123Z` and `.000000+00:00` keeps its zeros.
- Non-zero offset (never written by our runner, but the file is a trust boundary): convert to UTC, format `%Y-%m-%dT%H:%M:%S`, append the original fraction text if any, then `Z`.
- **Why not `isoformat()` after parsing**: it pads `.123` to `.123000` and drops `.000000`, which changes bytes a second time.

`run_at` stays `str` in the schema.

### Runner writes `Z`

`started.isoformat().replace("+00:00", "Z")` in both places that write `started_at` (`started` is `datetime.now(UTC)`).

### UTC per connection (gained in triage)

No code sets the session time zone. psycopg returns `timestamptz` in the session zone, and Pydantic does not convert: a server set to another zone would send `+05:30` for every field, despite this change. `make_pool` adds `"options": "-c TimeZone=UTC"` to the connection kwargs. One line; it covers every API route. The CLIs and the eval runner connect separately and are out of scope (no API body).

- **Alternative**: convert in each schema with a validator. More code for the same result.

### Tests

- `tests/test_response_bytes.py` compares each body with `to_json` of what the service returned, so it follows the service and stays green. Only its docstring line ("a string the service already formatted keeps its `+00:00`") changes.
- So the deliberate change is pinned by a new wire test instead: `GET /conversations` `updated_at` ends in `Z`, matching `^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?Z$`; `GET /quality` from `both_pass.json` (`2026-11-25T09:00:00+00:00`) sends exactly `"2026-11-25T09:00:00Z"`.
- `_utc_z` unit cases: `+00:00` -> `Z`; `Z` unchanged; `.123+00:00` -> `.123Z`; `.123456+00:00` -> `.123456Z`; `.000000+00:00` -> `.000000Z`; `+05:30` -> the UTC instant with `Z`; naive -> as stored; `"yesterday"` -> as stored; and `GET /quality` with an unparsable `started_at` is 200 with it unchanged.
- Quality fixtures stay `+00:00`: they stand for summaries written before this change.
- `test_openapi_contract.py` confirms the fixture is unchanged. If it does change, regenerate it and list the change in the PR.

## Risks

- A client comparing timestamp strings across fields now sees one format; one that hard-coded `+00:00` for `updated_at` breaks. Only the bundled frontend consumes the API, and it parses with `new Date`.
