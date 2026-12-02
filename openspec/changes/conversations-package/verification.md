## Checks Run

All run in this session on branch `refactor/93-conversations-package` at HEAD `6deae10`, clean working tree before this file was written.

| Command | Result |
| --- | --- |
| `uv run ruff check .` (backend/) | All checks passed |
| `uv run ruff format --check .` (backend/) | 111 files already formatted |
| `uv run python -m pytest tests/test_openapi_contract.py -q` (backend/) | 1 passed; `tests/fixtures/openapi.json` has no diff between `1d0f781` (before this change) and HEAD |
| `uv run python -m pytest -q` (backend/, Postgres up, db tests ran) | 413 passed, 1 skipped (the skip was already present before this change) |
| `npm run lint` (frontend/) | oxlint clean |
| `npm run build` (frontend/) | built; only the existing chunk-size warning |
| `npm test` (frontend/) | 54 files, 445 tests passed |
| `mkdocs build --strict` (repo root) | built, no broken link |
| `openspec validate conversations-package` | valid |
| `openspec validate --all` | 20 passed, 0 failed |
| `git grep` for `plumbline.conversations`, `conversations.py`, `test_conversations.py`, `deps import Recorder` in code and docs | no matches (run at 3.1) |

Not run, and why:
- Eval (`plumbline-eval`): not required, see Eval Results.
- Alembic drift check (`plumbline-drift`) and `datamodel` validate: the issue has no `db-change` label and the change adds no Alembic revision, so they do not apply.
- Frontend and datamodel code were not touched; the frontend checks above are the repo-wide suite, run for completeness.

## Scenario Coverage

The `specs` artifact is skipped (behaviour-preserving refactor, archived with `--skip-specs`), so there are no `#### Scenario:` entries. The change's own guarantees, from `proposal.md` and `design.md`, map to tests as follows.

| Guarantee | Test |
| --- | --- |
| Repo SQL returns the same results as the old module | `tests/test_conversations_repo.py` (4 db tests: insert keeps the title as given, resolve, list order, get, turns, indexed documents, update title, delete keeps answers) |
| Title rules: collapse whitespace, cut at 80 plus `…`, trim and 1-200 else `InvalidTitle`; invalid title never reaches the repo | `tests/test_conversations_service.py` (`test_title_from_question...`, `test_invalid_title_never_reaches_the_repo`, `test_rename_strips_and_accepts_200_characters`) |
| `InvalidTitle` has the same bases as before, so the error map still returns 422 | `test_conversations_service.py::test_invalid_title_is_a_422_error_like_the_old_one`, `tests/test_core_errors.py`, `tests/test_error_map.py::test_invalid_title_422` |
| `NotFound("Conversation not found")` for get, rename, delete; bodies identical | `test_conversations_service.py` (get/rename/delete unknown), `tests/test_conversations_api.py` (404 body asserted for get, rename, repeated delete) |
| Service returns public ids only (no internal id), tz-aware timestamps as `+00:00` ISO | `test_conversations_service.py::test_get_shapes...` and `test_rename_returns_public_dict_with_offset_iso...`; `test_conversations_api.py::test_responses_carry_no_internal_ids_at_any_depth` (recursive) |
| `get` runs its three reads in sequence with no transaction | `test_conversations_service.py::test_get_shapes...` (call order) and `test_get_without_turns_still_asks_for_indexed_documents` |
| `record_turn`: new vs resume, scope to `touch`, internal id not returned | `test_conversations_service.py::test_record_turn_new_conversation`, `test_record_turn_resumes_without_inserting` |
| `record_answer` raising leaves `touch` uncalled and the outer transaction rolled back | `test_conversations_service.py::test_record_turn_failure_skips_touch_and_rolls_back_the_outer_transaction` (re-entrant fake connection); real rollback in `tests/test_conversations_record_turn.py::test_recorder_failure_leaves_no_conversation` |
| Unknown conversation id behaviour preserved (pinned) | `test_conversations_service.py::test_record_turn_unknown_conversation_id_is_recorded_without_one` |
| Thin `Recorder` keeps the call signature; `get_recorder` builds it from `settings.llm` / `settings.embeddings` (`""` when unset, as before) | `test_conversations_service.py::test_recorder_binds_models_and_resolves`, `test_get_recorder_builds_the_service_recorder_from_settings`; `tests/test_chat_api.py` unchanged and passing |
| Create-then-join, scope copy surviving collection changes, on real tables | `tests/test_conversations_record_turn.py` (3 db tests) |
| URLs, statuses, bodies and OpenAPI unchanged | `tests/test_conversations_api.py`, `tests/test_openapi_contract.py` (fixture unchanged) |
| Boundary rules for `features/conversations/` and `LEGACY_SERVICE_IMPORTS` (unlisted fails, stale fails, `#N` required) | `tests/test_boundaries.py` (16 tests, incl. `test_feature_service_imports_only_what_adr_0005_allows`, `test_legacy_service_imports_have_no_stale_entry`, `test_legacy_service_imports_name_an_issue`) |

No uncovered guarantee found.

### Boundary rules: each failure shown once (task 2.2)

Each case was a temporary edit to a tracked file, the failing `tests/test_boundaries.py` output captured, the file restored (`git checkout`, or a byte-compared copy for `test_boundaries.py`) and `git diff` / `git status --porcelain` compared to the pre-case baseline before the next case. Every case ended with the tree back at baseline. Run at 2.2, before that task was committed; the clean 16-test pass is repeated in this session's full suite below.

| # | Temporary edit | Failing test and message |
| --- | --- | --- |
| 1 | `service.py`: `import fastapi` | `test_feature_service_imports_no_http_api_or_infra`: `conversations/service.py imports ['fastapi']` |
| 2 | `service.py`: `from plumbline import retrieval` | `test_feature_service_imports_only_what_adr_0005_allows`: `features/conversations/service.py imports ['plumbline.retrieval']` |
| 3 | `service.py`: import `plumbline.features.collections.repo` | `test_feature_service_imports_only_what_adr_0005_allows` and `test_no_feature_imports_another_features_repo`: `features/conversations/service.py imports plumbline.features.collections.repo` |
| 4 | `service.py`: remove the `record_answer` import | `test_legacy_service_imports_have_no_stale_entry`: `features/conversations/service.py no longer imports ['plumbline.feedback']` |
| 5 | allowlist issue changed to `"TBD"` | `test_legacy_service_imports_name_an_issue`: `features/conversations/service.py: plumbline.feedback has no #<number>` (the same string also edited the feedback routes entry, so `test_legacy_route_imports_name_an_issue` failed too) |
| 6 | `repo.py`: `from plumbline import feedback` | `test_feature_repo_imports_only_psycopg_and_core`: `conversations/repo.py imports ['plumbline.feedback']` |
| 7 | `schemas.py`: `import psycopg` | `test_feature_schemas_import_no_sql_or_repo`: `conversations/schemas.py imports ['psycopg']` |
| 8 | `routes.py`: import the conversations `repo` | `test_routes_import_only_what_adr_0005_allows`: `features/conversations/routes.py imports ['plumbline.features.conversations.repo']` |

## Eval Results

N/A per eval-plan: the eval plan states "N/A - behaviour-preserving move of conversations and the turn write into a package; answers are recorded with the same values and retrieval, prompts and the graph are unchanged." The issue carries no `answer-quality-change` label. No `db-change` label and no Alembic revision, so the drift check was not run and is not claimed.

## Deviations

- Task 2.2's text originally said to drop the #93 routes allowlist entry; that moved into 2.1 (the suite fails otherwise once the old module is deleted). `tasks.md` 2.2 was reworded.
- Task 3.1 was widened (approved) to the exact doc references and a new ADR 0005 "Known gaps" section; 3.1 also edits an Accepted ADR (records what #92 and #93 built); mention in the PR body.
- Old `tests/test_conversations.py` was replaced: its Postgres-backed recorder tests moved to `tests/test_conversations_record_turn.py`, the rest to the repo, service and API tests (mapping in `plan.md` of 2.1, now overwritten).
- `design.md` #95 note reworded (approved): `record_answer` currently opens its own transaction, nested as a savepoint inside `record_turn`'s.
- Known, accepted: an unknown `conversation_id` reaching `record_turn` records an answer with no conversation (today's behaviour, pinned by a test and a `ponytail:` note; `NotFound` when #98 moves chat's check). "`psycopg` only under `TYPE_CHECKING`" is not enforced (ADR Known gaps).
- Otherwise none from `design.md`.

## Verdict

PASS

Last line, full backend suite on the clean tree: `413 passed, 1 skipped in 96.74s (0:01:36)`
