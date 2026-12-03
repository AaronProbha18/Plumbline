## Task
Review fixes for #93 (one fix task, one commit): the 8 findings of `/rag-review` on `refactor/93-conversations-package` (1 blocking, 7 non-blocking). All tasks in `tasks.md` stay `[x]`; this is not a new checkbox.

## Scope
- Apply each fix below, file-level, with the exact before/after. Docs and verification text, one docstring, one type annotation, one test import move, one test comment. No behaviour change.
- Guides read: `docs/guides/backend-development-guide.md` (section 8 testing, style), ADR 0005. Claims re-checked against the tree as noted per fix.
- After the edits, re-run the checks so `verification.md` stays true (see Fix 2 and Checks).

## Not in scope
- Anything the review did not list. No new tests beyond the comment in Fix 8. No change to `tasks.md`, `design.md`, `proposal.md`.
- The `psycopg`-under-`TYPE_CHECKING` gap stays a documented known gap.

## Files
| File | Fixes |
| --- | --- |
| `openspec/changes/conversations-package/verification.md` | 1, 2 |
| `docs/adr/0005-backend-feature-packages.md` | 3, 4 |
| `backend/src/plumbline/features/conversations/service.py` | 5, 6 |
| `backend/tests/test_conversations_service.py` | 7, 8 |

## Fixes

**Fix 1 (blocking) `verification.md` ~line 69, Deviations.**
- Before: "- Old `tests/test_conversations.py` was replaced: its Postgres-backed recorder tests moved to `tests/test_conversations_record_turn.py`, the rest to the repo, service and API tests (mapping in `plan.md` of 2.1, now overwritten)."
- After: "- Old `tests/test_conversations.py` (15 tests) was deleted; none was dropped. Where each went (derived from `git show origin/main:backend/tests/test_conversations.py` against the new files):" followed by this table (inserted after the bullet):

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

- Honest gaps in that mapping (noted in the file, not hidden): the repo-level `get` reads only one turn; and no Postgres test reads back a whitespace-collapsed title (the collapse is unit-tested in the service).

**Fix 2 `verification.md` lines 3 and 17.** Re-run, not relabel.
- Run now: `grep -rn "plumbline\.conversations\b\|conversations\.py\|test_conversations\.py\|deps import.*Recorder" AGENTS.md docs README.md REVIEW.md backend/src backend/tests` and record the actual result (expected: no match outside `features.conversations`; the pattern is made precise so `features/conversations/...` paths do not match).
- Line 17 before: "| `git grep` for `plumbline.conversations`, `conversations.py`, `test_conversations.py`, `deps import Recorder` in code and docs | no matches (run at 3.1) |". After: the exact `grep -rn` command above and its real result.
- Line 3 before: "All run in this session on branch `refactor/93-conversations-package` at HEAD `6deae10`, clean working tree before this file was written." After: "All run in this session on branch `refactor/93-conversations-package`, on the tree after the review fixes (the fix commit follows `6e6aa5a`), clean working tree before this file was edited." The table rows are refreshed from the re-run in Checks below (counts may stay 413 passed, 1 skipped; record what the run reports).
- Add one sentence under Deviations: "The review fixes (docstring, type hints, test import, comments, doc wording) were applied after the first verification run; the full suite was run again afterwards."

**Fix 3 ADR line ~105-106 (`docs/adr/0005-backend-feature-packages.md`).**
- Before: "stream. Chat will call only `features.conversations.service` (enforced when #98\nremoves chat's legacy entry), never its repo. Values reach the service as"
- After: "stream. Chat will call only `features.conversations.service` once #98 removes its\nlegacy entry; chat already cannot import the repo\n(`test_no_feature_imports_another_features_repo`). Values reach the service as"
- Verified against `tests/test_boundaries.py`: that test exists, globs `features/*/*.py` (so `chat/routes.py` is covered) and fails when a feature imports another feature's `repo`. The chat route's own legacy entry is `plumbline.graph` (#98), which is what "its legacy entry" refers to. Wrap lines to match the surrounding paragraph.

**Fix 4 ADR line ~96-98.**
- Before: "no database error caught inside it. A caught `UniqueViolation` inside a\ntransaction aborts it, so a service that must catch one inside a transaction\nuses a savepoint or checks before inserting. `record_answer` currently opens its"
- After: "no database error caught inside it. A caught `UniqueViolation` aborts the\nsurrounding transaction, so a service that must catch one uses a savepoint or\nchecks before inserting. `record_answer` currently opens its"
- Same meaning as the existing sentence (which #92 wrote; this task only removes the repeated phrase). The Postgres behaviour behind it (an error inside a transaction block aborts it until rollback or savepoint) is standard but is not re-verified here; the claim is unchanged from #92.

**Fix 5 `service.py` line 1.**
- Before: `"""Conversations: titles, and the public shape of saved chats."""`
- After: `"""Saved conversations: title rules, public-id views, and recording a chat turn."""`

**Fix 6 `service.py` lines ~143-148 (`Recorder.__call__`).**
- Before: `question,` / `result,` / `threshold,`
- After: `question: str,` / `result: dict,` / `threshold: float,` (the exact types of `record_turn`'s `question`, `result`, `threshold`).

**Fix 7 `test_conversations_service.py` lines ~343-344.**
- Remove the two in-function lines `from plumbline.api.deps import get_recorder` and `from plumbline.core.settings import Settings`; add them to the top import block in isort order: `from plumbline.api.deps import get_recorder` before `from plumbline.core.errors ...`, and `from plumbline.core.settings import Settings` after it.
- Cycle check: `plumbline.api.deps` imports `features.conversations.service`; the service imports nothing from `api`, and `tests/test_conversations_api.py` and `tests/test_chat_api.py` already import `plumbline.api.deps` at module top, so there is no cycle. Confirm with the test run.

**Fix 8 `test_conversations_service.py` line ~156 (`test_get_without_turns_still_asks_for_indexed_documents`).**
- Before: the `def` line is directly followed by `fake = use(`.
- After: add the first body line `# kept from the old get: it queried documents even with no citations` before `fake = use(`.

## Tests
No new tests. Existing tests prove nothing regressed; Fix 7's move is exercised by the same test.

## Checks to run
From `backend/` (Windows: `python -m pytest`):
- `uv run ruff check . && uv run ruff format --check .`
- `uv run python -m pytest tests/test_conversations_service.py tests/test_boundaries.py -q`
- `uv run python -m pytest -q` (full suite; refresh the count in `verification.md`)
From the repo root: `mkdocs build --strict`, `openspec validate --all`, the Fix 2 `grep -rn`. Then `git diff --stat` shows only the four files in the Files table plus `plan.md`.

## Risks / Questions
- **Re-running verification.** The fixes change code files after `verification.md` was written, so Fix 2 refreshes its checks in the same commit. Question: should I also bump the "Last line" to the new suite result? Recommendation: yes, one run, one commit.
- **Fix 1 states two gaps openly** (repo `get` reads one turn; no Postgres read-back of a collapsed title). They are true today; say if you would rather add a test than disclose them.
- **Fix 3 drops the "(enforced when #98 ...)" wording you approved**, as you now direct. The new text claims only what `test_no_feature_imports_another_features_repo` enforces today.
- **`plan.md` is committed in this repo** (archived changes keep theirs), so this fix plan overwrites the 3.1 plan in the fix commit. Say if you would rather keep the 3.1 plan; I would not (rag-plan overwrites by design).
