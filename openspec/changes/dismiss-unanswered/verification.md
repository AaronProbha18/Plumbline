## Checks Run

All run in this session on branch `feat/60-dismiss-unanswered` at the head of the branch (frontend lint, tsc and tests and `openspec validate dismiss-unanswered` re-run after the last spec edit; backend and datamodel have no changes since their runs above), except where marked.

| Command | Result |
| --- | --- |
| `uv run ruff check .` (backend/) | All checks passed |
| `uv run ruff format --check .` (backend/) | 70 files already formatted |
| `uv run python -m pytest -q` (backend/; `uv run pytest` hits a uv trampoline error on this machine) | 292 passed, 1 skipped |
| `npm run lint` (frontend/) | oxlint clean |
| `npx tsc -b` (frontend/) | clean |
| `npm run build` (frontend/) | built |
| `npm test` (frontend/, run from `D:\`; a lower-case drive letter makes vitest fail to find its suite) | 349 passed (45 files) |
| `PYTHONPATH=tools uv run --active python tools/validate.py --model models/plumbline` (datamodel/; `make` is not installed) | 1 domains, 6 tables, 0 errors |
| `uv run python -m pytest -q` (datamodel/) | 46 passed, 4 skipped (Postgres/psql-gated drift and DDL tests) |
| `openspec validate --all` | 17 passed, 0 failed |
| Drift check (`tools/drift.py`, Alembic head vs generated DDL) | **PENDING CI.** Not run by me. The implementing subagent reported "no drift" locally; that is not evidence from this session. `plumbline-drift` must be green on the PR. |
| `mkdocs build --strict` | **PENDING CI.** mkdocs is not installed here. |
| UI look-and-feel (REVIEW.md "Look at it") | Confirmed by the user in the browser after the App Shell design alignment and the hover tints. |

## Scenario Coverage

Mapping from test names and file diffs; mostly new tests from this change, grouping and range scenarios predate it.

| Spec scenario | Test |
| --- | --- |
| Same question grouped | `test_unanswered.py::test_case_and_spacing_group_into_one`, `test_repeated_question_makes_one_row` |
| Marked wrong with a reason | `test_unanswered.py::test_latest_event_reason_wins` |
| Outside the range | `test_unanswered.py::test_range_filters_events_before_counting`, `test_unanswered_api.py::test_days_filters_the_range` |
| Invalid range | `test_unanswered_api.py::test_invalid_days_is_422` |
| Refusal links and the count updates | `UnansweredPage.test.tsx` "links every row to the Documents page"; `unanswered.dom.test.tsx` sidebar count test |
| Sidebar count excludes dismissed questions | `test_unanswered_api.py::test_dismissed_filter_and_default_count`; `unanswered.dom.test.tsx` sidebar count test |
| Dismiss leaves the list, data unchanged | `test_unanswered.py::test_dismiss_leaves_answers_and_feedback_and_later_refusal_stays_hidden`; `test_unanswered_api.py::test_dismiss_hides_the_group` |
| Asked again while dismissed | `test_unanswered.py::test_dismiss_leaves_answers_and_feedback_and_later_refusal_stays_hidden` |
| Marked wrong needs a reason | `test_unanswered.py::test_dismiss_marked_wrong_requires_reason_and_stores_it`, `test_latest_event_decides_the_reason_rule`; `test_unanswered_api.py::test_dismiss_marked_wrong_without_reason_is_422`; `unanswered.dom.test.tsx` reason-form tests |
| Restore returns the full count | `test_unanswered.py::test_restore_returns_the_group_with_its_full_count`; `test_unanswered_api.py::test_restore_returns_the_group_with_its_full_count` |
| Undo restores the question | `unanswered.dom.test.tsx` "Undo after a dismiss restores the question" and "the Undo toast goes away after eight seconds" |
| Unknown question | `test_unanswered.py::test_dismiss_unknown_id`, `test_restore_unknown_id`; `test_unanswered_api.py::test_dismiss_unknown_id_is_404`, `test_restore_unknown_id_is_404` |
| Keyboard and contrast | `unanswered.dom.test.tsx` (dialog opens on the first radio, Fixed preselected, focus returns to Dismiss on Cancel); contrast assertions added to `design-tokens.test.ts` |

Migration 0004 upgrade, backfill and downgrade: `test_migrations.py::test_unanswered_backfill` and the neighbouring revision tests.

## Eval Results

N/A per eval-plan (no `answer-quality-change` label; retrieval and prompts untouched).

## Deviations

- The page follows the Plumbline App Shell design (user request after planning): a modal reason dialog, an Open / Dismissed segmented control, an Undo toast after a dismiss and hover tints. The Undo toast and Fixed preselected in the dialog are not in the spec; the backend still returns 422 without a reason.
- The design's tab counts and "since dismissed" detail need API fields that do not exist. Not built; follow-up issue.
- Backfill ids are generated in Python inside migration 0004 using a local copy of `new_public_id`, because SQL cannot produce the `uq_` format practically and migrations must not import app code.
- The datamodel validator forces the open-question id `OQ-UNANSWERED_QUESTIONS-001` in the YAML; the text points to OQ-ANSWERS-001.
- Extra files beyond the task files: `datamodel/tests/test_plumbline_model.py` (pins the column list), `docs/guides/backend-development-guide.md`, `docs/guides/frontend-development-guide.md` (contracts changed).
- The Unanswered page takes an `onChanged` prop; `AppShell` passes the existing `onAnswer` refresh to it.

## Verdict

PASS locally, with two checks pending CI: `plumbline-drift` and `mkdocs build --strict`. Neither is recorded as passed.
