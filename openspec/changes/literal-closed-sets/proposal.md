Issue: #131

Follow-up to #109, which typed closed sets as `str` in response models (decision C there): a CHECK widened without the matching `Literal` would turn a valid row into a 500.

## Why

The OpenAPI document says these fields are any string, though each holds one of a few values. Clients cannot see the set, and nothing ties a response field to the CHECK or code that closes it.

## What Changes

- **One `Literal` per closed set**, reused by requests and responses. A set used by one feature lives in that feature's `schemas.py`; a set shared across features lives in `core` (ADR 0005: `schemas.py` imports only `pydantic` and `core`):
  - `core/vocab.py` (new): `FeedbackReason` (`wrong`, `incomplete`, `wrong_source`, `should_have_answered`, `other`), the one set two features share; `FeedbackRequest.reason` and `UnansweredItem.feedback_reason` use it.
  - `features/unanswered/schemas.py`: `DismissalReason` (`fixed`, `not_a_problem`, `other`), used by `DismissRequest.reason` and `UnansweredItem.dismissal_reason`; `UnansweredReason` (`not_in_documents`, `marked_wrong`) for `UnansweredItem.reason`.
  - `features/jobs/schemas.py`: `JobKind` (`recheck_all`), `JobState` (`queued`, `running`, `succeeded`, `failed`).
  - `features/quality/schemas.py`: `EvalResult` (`PASS`, `FAIL`) for `Measured.result` and `ConnectorQuality.result`.
  - `features/system/schemas.py`: `HealthResponse.status: Literal["ok"]`; `ModelStatus.status: Literal["active", "unavailable"]`.
- **Drift test** (new): for each CHECK-backed set, read the constraint from `pg_constraint` and assert its values equal the `Literal`'s. A CHECK widened without the `Literal` fails CI before it can reach a response, which removes the reason #109 kept `str`.
- **Producer tests** (new) for the sets closed in code: each producer's outputs are within its `Literal` (unanswered `reason` from the repo query, quality `result` from `load_quality`, model `status` from `check_chat_model`, health `status` from the route).
- **Boundary test** tightened: no feature `schemas.py` imports another feature's `schemas` (today's test bans only `psycopg` and `repo`, looser than the ADR), shown failing once.
- **ADR 0005** anatomy section gains: "Sets shared across features live in `core`."
- **OpenAPI fixture** regenerated: the response fields gain `enum` (or `const` for one-value sets). Request schemas are unchanged, since their values do not change.
- **Byte test** unchanged and green: `Literal` and `str` write the same JSON.

## Non-Goals

- Changing any CHECK, any migration, or any value in a set.
- Free-text messages: model status `reason` and documents `failed[].reason` stay `str` (the model `reason` can carry #119's fallback text; a list of messages would go stale).

## Capabilities

### New

- `closed-response-sets`: closed sets are typed in the API contract and kept in step with what closes them.

### Modified

- none

## Risk

| Area | Yes/No | Note |
| --- | --- | --- |
| Answer quality (retrieval, ranking, chunking, embeddings, prompts, graph) | No | |
| Connector / ingestion | No | |
| Auth / document ACLs | No | |
| Public API or stream contract | Yes (deliberate) | OpenAPI gains enums on 9 response fields; bodies byte-identical (tested). A `Literal` narrower than its source would 500; the drift and producer tests guard it. |
| Persistence / migration | No | CHECKs read, not changed. |
| New external dependency or service | No | |

## Impact

`backend/src/plumbline/core/vocab.py` (new), `features/{feedback,unanswered,jobs,quality,system}/schemas.py`; `tests/test_boundaries.py`; `docs/adr/0005-backend-feature-packages.md`; new `tests/test_closed_sets.py`; `tests/fixtures/openapi.json`.
