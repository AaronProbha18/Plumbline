## Checks Run

| Command | Result |
| --- | --- |
| `cd backend && uv run ruff check .` | All checks passed |
| `cd backend && uv run ruff format --check .` | 70 files already formatted |
| `cd backend && uv run pytest -q` | Did not run: `uv trampoline failed to canonicalize script path` (environment error, twice) |
| `cd backend && uv run python -m pytest -q` | 297 passed, 1 skipped (DB tests ran); re-run after the review fixes |
| `cd frontend && npm run lint` | oxlint clean |
| `cd frontend && npm run build` | built; only the existing chunk-size warning |
| `cd frontend && npm test` | 45 files, 353 tests passed |
| `openspec validate unanswered-tab-counts` | valid |
| `python scripts/check_links.py` | links ok (208 files, re-run after the review fixes) |
| `mkdocs build --strict` | not run: mkdocs not installed locally; not an AGENTS.md command. Pending CI |
| Drift check | N/A: no `db-change` label, no Alembic revision |

## Scenario Coverage

| Spec scenario | Test |
| --- | --- |
| Same question grouped | `test_case_and_spacing_group_into_one`, `test_repeated_question_makes_one_row` |
| Marked wrong with a reason | `test_marked_wrong_carries_the_reason`; UI: "words a wrong-marked reason as text" |
| Outside the range | `test_range_filters_events_before_counting`, `test_days_filters_the_range`, `test_counts_follow_the_range_and_are_zero_when_empty` |
| Invalid range | `test_invalid_days_is_422` |
| New fields expose nothing internal | `test_shape_and_no_internals` |
| Empty state | UnansweredPage.test "shows the empty state only when there are no rows" |
| Add a document | UnansweredPage.test "links every row to the Documents page" |
| Keyboard, themes and contrast | Indirect only: `shell/a11y.test.tsx`, `design-tokens.test.ts` (contrast tokens); reason-as-text test. No test targets this page's keyboard use. New text reuses the existing row span, no new colour |
| Tab counts | `test_counts_cover_both_states_whichever_is_listed`, `test_counts_are_the_same_for_both_tabs`, UnansweredPage.test "shows each tab with its count", unanswered.dom.test "tabs show their counts, which follow a dismiss" |
| Asked again after dismissal | `test_count_since_dismissed_counts_only_later_asks`, `test_count_since_dismissed_is_in_range_only`, UnansweredPage.test "shows the dismissal date and the asks since" |
| Not asked again after dismissal | UnansweredPage.test "shows no 'since dismissed' text when it was not asked again" |

## Eval Results

N/A per eval-plan.

## Deviations

- none from design.md: after review, `list_groups` runs one query and splits the rows in Python.
- Guides updated after review (backend line 83, frontend `unanswered/` entries).
- Keyboard/contrast scenario has no page-specific test (see above). Pre-existing scenario, unchanged behaviour.

## Verdict

PASS. Open item: the UI has not been looked at in a browser in light and dark mode (REVIEW.md, "Look at it"); a person must do this before merge. Keyboard/contrast has only indirect test coverage (see above).
