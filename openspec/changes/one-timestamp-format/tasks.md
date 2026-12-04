## 1. Wire format

- [ ] 1.1 Conversations: `_summary` returns the `datetime`; `ConversationSummaryResponse.updated_at` is `datetime`. Delete `core/types.py` (`IsoDatetime`) and `tests/test_core_types.py` (grep first: no other user). Wire test: `GET /conversations` `updated_at` ends in `Z` and matches `^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?Z$`. `test_openapi_contract.py` passes with the fixture unchanged (if not, regenerate and note it for the PR).
- [ ] 1.2 Quality: `_utc_z` in `features/quality/service.py` applied to `run_at`, per design.md. Unit test, one case each: `+00:00` -> `Z`; `Z` unchanged; `.123+00:00` -> `.123Z`; `.123456+00:00` -> `.123456Z`; `.000000+00:00` -> `.000000Z`; `+05:30` -> UTC with `Z`; naive -> as stored; `"yesterday"` -> as stored. Wire test: `GET /quality` from `both_pass.json` sends `"run_at":"2026-11-25T09:00:00Z"`; a summary with an unparsable `started_at` gives 200 with it as stored.
- [ ] 1.3 Eval runner writes `started_at` as `...Z` in both places. Test: a summary the runner writes has `started_at` ending in `Z`.
- [ ] 1.4 `make_pool` sets `"options": "-c TimeZone=UTC"`. Test: a pooled connection's `SHOW TimeZone` is `UTC`.

## 2. Tests and docs

- [ ] 2.1 `tests/test_response_bytes.py` docstring: drop "a string the service already formatted keeps its `+00:00`"; every timestamp is written with `Z`. Backend guide "Timestamps" note: remove `IsoDatetime`; every timestamp is a `datetime` field, written as UTC `Z`. Full suite and `python scripts/check_links.py` pass.
