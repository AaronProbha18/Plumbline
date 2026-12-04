Issue: #130

Follow-up to #109 (task 1.2), which kept two timestamp formats so bodies stayed byte-identical.

## Why

The API writes timestamps two ways. Raw `datetime` fields (documents `created_at`, unanswered `last_asked_at`/`dismissed_at`, job timestamps) go out as `...Z`. Conversations' `updated_at` (formatted by the service with `.isoformat()`) and quality's `run_at` (the eval summary's `started_at` text, passed through) go out as `...+00:00`. Clients see one API, so they should see one format.

## What Changes

- **One format: UTC with `Z`.** Chosen because most fields already produce it; only two fields change on the wire.
- **Conversations `updated_at`**: the service returns the `datetime`; the schema field is plain `datetime`, so Pydantic writes `Z`. `IsoDatetime` (`core/types.py`) and its test are deleted, since nothing else uses it.
- **Quality `run_at`**: `load_quality` normalizes the stored `started_at` text to UTC `Z`. Text that cannot be parsed, or has no UTC offset, is returned exactly as stored (the summary file is a trust boundary: never a guess, never a 500). Fractional-second digits are kept as written.
- **Eval runner**: writes `started_at` as `...Z` from now on.
- **UTC per connection**: the API pool sets the session `TimeZone=UTC`, so a database server in another zone cannot turn `Z` into `+05:30`. Today `Z` depends on the server default (added in triage; see design.md).
- **Tests**: a wire test pins the exact text of both changed fields. The byte test compares each body with the service's own output, so it stays green on its own; its docstring line about `+00:00` is updated. The OpenAPI fixture is expected not to change (both fields stay `string`, `updated_at` keeps `format: date-time`); the contract test confirms it.
- **Docs**: the backend guide's "Timestamps" note loses `IsoDatetime`. ADR 0005 does not mention `IsoDatetime` (checked), so it does not change.

## Non-Goals

- Changing stored eval summaries or committed baselines (old `+00:00` files are normalized when read).
- Timestamps in non-API outputs (CLI exports, eval report files other than `started_at`).
- Changing the precision of any timestamp.

## Capabilities

### New

- `api-timestamps`: the one timestamp format for API responses and new eval summaries.

### Modified

- none

## Risk

| Area | Yes/No | Note |
| --- | --- | --- |
| Answer quality (retrieval, ranking, chunking, embeddings, prompts, graph) | No | |
| Connector / ingestion | No | |
| Auth / document ACLs | No | |
| Public API or stream contract | Yes (deliberate) | Two fields change suffix: conversations `updated_at`, quality `run_at` (`+00:00` -> `Z`). The frontend parses both with `new Date(...)`, which accepts either. |
| Persistence / migration | No | Session time zone only; stored values unchanged. |
| New external dependency or service | No | |

## Impact

`backend/src/plumbline/features/conversations/{service,schemas}.py`, `features/quality/service.py`, `evals/runner.py`, `infra/db.py`, `core/types.py` (deleted); `tests/test_core_types.py` (deleted), `tests/test_response_bytes.py`, a new wire test; `docs/guides/backend-development-guide.md`.
