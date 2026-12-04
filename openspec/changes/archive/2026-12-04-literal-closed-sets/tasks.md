## 1. Guards first

- [x] 1.1 `tests/test_closed_sets.py` drift test: `check_values(conn, table, column)` reads the CHECK from `pg_constraint`; assert job `kind`/`state`, `feedback.reason` and `unanswered_questions.dismissal_reason` against the values in design.md (literal sets in the test for now). Green on today's database.
- [x] 1.2 Producer tests in the same file: unanswered `reason` (both values occur), quality `result` and connector `result`, every branch of `check_chat_model`, health `status`. Values asserted against literal sets for now. Green on today's code.
- [x] 1.3 Boundary test: no feature `schemas.py` imports another feature's `schemas`. Show it failing once with a deliberate cross-feature import, then revert; green on today's code.

## 2. Literals

- [x] 2.1 `core/vocab.py` with `FeedbackReason`; `DismissalReason` and `UnansweredReason` in unanswered's schemas; `FeedbackRequest`, `DismissRequest` and `UnansweredItem` use them. Switch the 1.1/1.2 assertions for these sets to `get_args(...)`. Byte test green; request schemas in the OpenAPI fixture unchanged.
- [x] 2.1b One-definition test (added after verify found the "Shared request and response set" scenario uncovered): no `features/*/schemas.py` spells out `FeedbackReason` (only `core/vocab.py`) or a second `DismissalReason`; the four request/response fields name the shared alias in the AST. Shown failing once on a pasted copy.
- [x] 2.2 `JobKind`, `JobState`, `EvalResult`, and the two system status `Literal`s; switch the remaining assertions to `get_args(...)`. Byte test green.
- [x] 2.3 ADR 0005 anatomy section: "Sets shared across features live in `core`." `python scripts/check_links.py` passes.
- [x] 2.4 Fixture regenerated in 2.1 and 2.2; diff checked to contain only these nine fields (`enum`/`const` on the response fields listed in the PR body). Both #109 snapshot tests stay green (if not, stop and ask). Full suite passes.
- [x] 2.5 Backend guide §2.8: a closed set is a `Literal`, defined once (REVIEW.md: contract changed, guide changes in the same diff). Comment on the `FeedbackReason` loop in the one-definition test.
