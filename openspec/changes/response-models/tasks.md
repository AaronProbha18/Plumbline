## 1. Type and byte test

- [x] 1.1 `IsoDatetime` in `core` (`when_used="json"`). Unit test: JSON output equals `jsonable_encoder` for UTC and a non-UTC offset, and `model_dump()` returns a `datetime`. Confirm the JSON schema has `format: date-time` and record the result (add it explicitly if missing).
- [x] 1.2 `tests/test_response_bytes.py` with every route and shape variant listed in `design.md`, comparing response bytes with the service dict rendered as the old route rendered it. Committed green on today's dict routes, before any model.

## 2. Models, one feature group per commit

- [x] 2.1 collections, conversations, documents: response models and `response_model` with `exclude_unset`; the byte test stays green.
- [x] 2.2 unanswered and jobs: response models (re-check resolved/still optional fields, job states); the byte test stays green.
- [x] 2.3 quality (`state`-discriminated union), connectors, system (`HealthResponse`, `ModelStatus`); the byte test stays green.

## 3. OpenAPI and docs

- [x] 3.1 Take the pre-change fixture from git into `tests/fixtures/openapi.before-109.json`; add the additions-only test (each snapshot operation equals the new one without the `content` of its 2xx responses), a test that every old `components/schemas` entry is unchanged, and the named-model test (every JSON success response is a `$ref`, exempt list exactly the 8 routes that return 204 and `POST /chat`); `tests/fixtures/openapi.json` was regenerated in 2.1-2.3. Full suite passes.
- [x] 3.2 ADR 0005: remove the "Temporary exception" paragraph; `schemas.py` holds request and response models. Backend guide: `IsoDatetime`, `int | float`, optional-with-default plus `exclude_unset`, field order, dropped undeclared keys.
