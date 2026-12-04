## Checks Run

Run this session on branch `refactor/131-literal-closed-sets` (HEAD 9429867), Windows, from `backend/` unless noted.

| Command | Result |
| --- | --- |
| `uv run ruff check .` | All checks passed |
| `uv run ruff format --check .` | 143 files already formatted |
| `uv run python -m pytest -q -rs` | 603 passed, 1 skipped (DB tests ran; Postgres was up) |
| `openspec validate literal-closed-sets` (repo root) | Change is valid |
| `openspec validate --all` (repo root) | 22 passed, 0 failed |
| `python scripts/check_links.py` (repo root) | links ok (355 files) |

Not run: frontend (`npm run lint`, `npm run build`, `npm test`): no frontend file changed. Drift check (`datamodel/`): not applicable, no `db-change` label and no Alembic revision.

**Skipped test:** `tests/test_models.py:67`, reason: "needs Ollama on localhost:11434 and PLUMBLINE_LLM/EMBEDDINGS=ollama:*". Pre-existing, not added by this change.

### Full suite on every commit

Each commit checked out detached, `uv run python -m pytest -q`, in order:

| Commit | Result |
| --- | --- |
| c41a667 1.1 CHECK drift test | 588 passed, 1 skipped |
| c05db06 1.2 producer tests | 600 passed, 1 skipped |
| b497e39 1.3 schemas import allowlist | 601 passed, 1 skipped |
| add9ace 2.1 FeedbackReason + unanswered Literals (+fixture) | 601 passed, 1 skipped |
| cba167b 2.2 jobs, quality, system Literals (+fixture) | 601 passed, 1 skipped |
| fdaee4b 2.3 ADR 0005 | 601 passed, 1 skipped |
| 59ac994 2.4 tick | 601 passed, 1 skipped |
| 9726472 2.1b one-definition test | 603 passed, 1 skipped |
| 9429867 2.5 backend guide + test comments (HEAD, full suite re-run after ff3d6e8's tasks.md-only change) | 603 passed, 1 skipped |

ff3d6e8 (tasks.md only, adds 2.1b) was not run on its own; HEAD 9429867 was run after it. The branch was rebuilt once (first attempt put the final tree into the early commits); this per-commit run is the check that the rebuild left each commit self-contained.

## Scenario Coverage

| Spec scenario | Test |
| --- | --- |
| Enum in the OpenAPI document | `test_openapi_contract.py::test_openapi_matches_fixture` (the regenerated fixture holds the nine `enum`/`const` fields). Indirect: no test asserts the values themselves. |
| Shared request and response set | `test_closed_sets.py::test_shared_sets_are_defined_once` (no schemas file spells the feedback values; the dismissal values once) and `::test_request_and_response_name_the_shared_set` (AST: the four fields name the shared alias). Failed on a pasted copy of the `Literal`, passed after revert. |
| Bodies unchanged | `test_response_bytes.py` (whole file, route-level tests) |
| CHECK-backed set | `test_closed_sets.py::test_check_matches_the_set` (jobs.kind, jobs.state, feedback.reason, unanswered_questions.dismissal_reason) |
| Code-closed set | `test_closed_sets.py::test_unanswered_reason_values`, `::test_quality_results`, `::test_model_status_values` (8 branches), `::test_health_status_is_ok` |

## Eval Results

N/A per eval-plan (response typing and OpenAPI document only).

## Deviations

- `check_values` matches `\(col = ` rather than `ANY (ARRAY[...])`: `jobs.kind` is a one-value CHECK that Postgres renders as `kind = 'recheck_all'::text`. Approach unchanged; asserts exactly one match.
- 2.4 reworded: fixture regenerated inside 2.1 and 2.2 so every commit is green.
- 1.3 boundary test is an allowlist (`pydantic`, stdlib, `plumbline.core`), per ADR 0005, not only a cross-feature `schemas` ban. Shown failing once on an import from `features.feedback.service`, then reverted.
- Task 2.1b added after the first verify (scenario "Shared request and response set" had no test). `DismissalReason` stays in unanswered's schemas: both its users are in that feature, and `core` holds only sets shared across features. The test enforces one definition, wherever it lives.
- Task 2.5 added after the first review (CHANGES, 1 blocking: REVIEW.md requires the matching guide to change with a contract change). Backend guide §2.8 gains the closed-set rule. Review's `shrink` finding on the `FeedbackReason` loop was declined: the loop catches a local `FeedbackReason = str`, which lists no values; a comment now says so.
- Fields that gained `enum`/`const` (36 added fixture lines, nothing removed, request schemas unchanged): `ConnectorQuality.result` enum; `Measured.result` enum; `HealthResponse.status` const "ok"; `JobResponse.kind` const "recheck_all"; `JobResponse.state` enum; `ModelStatus.status` enum; `UnansweredItem.reason` enum; `UnansweredItem.feedback_reason` enum; `UnansweredItem.dismissal_reason` enum. Both #109 snapshot tests stayed green.

## Verdict

PASS
