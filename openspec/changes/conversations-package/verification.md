## Checks Run

All run in this session on branch `refactor/93-conversations-package`, on the tree after the review fixes (the fix commit follows `6e6aa5a`), clean working tree before this file was edited. The three frontend rows come from the first run; no frontend file changed since.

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
| `grep -rIn "plumbline\.conversations\b\|conversations\.py\|test_conversations\.py\|deps import.*Recorder" AGENTS.md docs README.md REVIEW.md backend/src backend/tests` | no matches (exit 1). Without `-I`, two matches in ignored `__pycache__/*.pyc` files left from the deleted modules; not tracked |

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
- Old `tests/test_conversations.py` (15 tests) was deleted; none was dropped. Where each went (derived from `git show origin/main:backend/tests/test_conversations.py` against the new files):

| Old test | New home |
| --- | --- |
| `test_create_titles_from_the_question` | `test_conversations_service.py::test_title_from_question_collapses_whitespace_and_cuts_at_80` (whitespace) and `::test_record_turn_new_conversation` (`conv_` id, title passed to `insert`); the stored title read back through Postgres is only the unpadded case in `test_conversations_record_turn.py::test_recorder_creates_then_joins` |
| `test_create_cuts_long_titles` (200 and 80 characters) | `test_conversations_service.py::test_title_from_question_collapses_whitespace_and_cuts_at_80` (80 kept, 81 cut) and `::test_record_turn_new_conversation` (90 characters cut); `test_conversations_repo.py::test_insert_keeps_the_title_and_resolve_round_trips` (repo stores the title as given). The 200-character case is not repeated; it is the same rule |
| `test_resolve` | `test_conversations_repo.py::test_insert_keeps_the_title_and_resolve_round_trips` |
| `test_touch_moves_a_conversation_to_the_top` | `test_conversations_repo.py::test_list_all_newest_first_and_empty` |
| `test_list_all_empty` | same repo test, and `test_conversations_service.py::test_list_all_maps_rows_and_empty` |
| `test_get_returns_turns_in_order` | `test_conversations_record_turn.py::test_recorder_creates_then_joins` and `test_conversations_api.py::test_get_returns_the_turns` (two turns in order on Postgres); `test_conversations_service.py::test_get_shapes_public_turns_in_order_and_hides_the_internal_id` (shape). The repo test reads one turn, so the SQL ordering is proven through the first two |
| `test_get_marks_deleted_sources_and_keeps_the_answer` | `test_conversations_api.py::test_deleted_source_is_marked_and_the_answer_stays`; `test_conversations_repo.py::test_get_scope_turns_and_indexed_documents` (`indexed_document_ids` returns only existing documents); service shaping of `indexed` true/false in the `get_shapes` test |
| `test_get_unknown` | `test_conversations_service.py::test_get_unknown_is_not_found_and_stops`, `test_conversations_api.py::test_get_unknown_is_404`, and the `get` None assertion in the repo test |
| `test_rename_trims_and_updates` | `test_conversations_service.py::test_rename_strips_and_accepts_200_characters` and `::test_rename_returns_public_dict_with_offset_iso_and_unknown_is_not_found`; `test_conversations_api.py::test_rename_updates_the_title`; repo `update_title` in `test_update_title_and_delete_keep_answers` |
| `test_rename_rejects_invalid_titles` (empty, blank, 201) | `test_conversations_service.py::test_invalid_title_never_reaches_the_repo` (no repo call); `test_conversations_api.py::test_rename_rejects_invalid_titles` (422 and the title kept) |
| `test_rename_unknown` | `test_conversations_service.py::test_rename_returns_public_dict_with_offset_iso_and_unknown_is_not_found`, `test_conversations_api.py::test_rename_unknown_is_404` |
| `test_delete_keeps_answers_and_feedback` | `test_conversations_repo.py::test_update_title_and_delete_keep_answers` (answers stay with a null conversation) and `test_conversations_api.py::test_delete_keeps_the_rated_answer` (the answer and its rating stay) |
| `test_recorder_creates_then_joins` | `test_conversations_record_turn.py` (same name, now on `service.Recorder`) |
| `test_recorder_failure_leaves_no_conversation` | `test_conversations_record_turn.py` (same name; real rollback) |
| `test_scope_is_copied_...` | `test_conversations_record_turn.py::test_scope_is_copied_on_answers_and_conversations_and_survives_collection_changes` (same body; the old name's "rename and delete" was never exercised, so the name was corrected) |

  Gaps: the repo-level `get` test reads only one turn, and no Postgres test reads back a whitespace-collapsed title; the service tests cover the collapse.
- The review fixes (docstring, type hints, test import, comments, doc wording) were applied after the first verification run; the full suite was run again afterwards.
- `design.md` #95 note reworded (approved): `record_answer` currently opens its own transaction, nested as a savepoint inside `record_turn`'s.
- Known, accepted: an unknown `conversation_id` reaching `record_turn` records an answer with no conversation (today's behaviour, pinned by a test and a `ponytail:` note; `NotFound` when #98 moves chat's check). "`psycopg` only under `TYPE_CHECKING`" is not enforced (ADR Known gaps).
- Otherwise none from `design.md`.

## Verdict

PASS

Last line, full backend suite on the clean tree: `413 passed, 1 skipped in 137.11s (0:02:17)`
