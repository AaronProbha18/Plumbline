## Checks Run

| Command | Result |
| --- | --- |
| `cd backend && uv run ruff check .` | All checks passed |
| `cd backend && uv run ruff format --check .` | 70 files already formatted |
| `cd backend && uv run python -m pytest -q -rs` | 299 passed, 1 skipped (Ollama-only `test_models.py:66`); db tests ran (re-run after task 3.2). Plain `uv run pytest` fails locally with a uv trampoline path error, so `python -m pytest` was used |
| `cd frontend && npm run lint` | clean (oxlint, no findings) |
| `cd frontend && npm run build` | built OK (chunk-size advisory only) |
| `cd frontend && npm test` | 45 files, 356 tests passed |
| `openspec validate limit-unanswered` | valid |
| Drift check | N/A: no `db-change`, no Alembic revision |

## Scenario Coverage

| Spec scenario | Test |
| --- | --- |
| More groups than the limit | `test_items_are_capped_at_the_limit_newest_first` (backend); `UnansweredPage.test.tsx` "says how many exist when the tab has more groups than are listed" |
| Fewer groups than the limit | `test_fewer_than_the_limit_are_unchanged`; `UnansweredPage.test.tsx` "says nothing about a limit when every group is listed" |
| Sidebar count past the limit | `App.test.tsx` "shows the true open count when items is shorter than counts.open" |
| Existing scenarios (grouping, range, 422, tab counts, dismissal, sidebar excludes dismissed, empty state, etc.) | Unchanged; covered by the existing suite, which passes |

Manual check by the user in the running app with 137 seeded open groups (seed removed afterwards): sidebar count and "Showing the 100 most recent of N" message behaved as specified, light and dark. The keyboard/contrast scenario has no new automated test (new text is plain text).

## Eval Results

N/A per eval-plan (no `answer-quality-change` label; no eval-plan.md).

## Deviations

- Task 3.2 was added during review to cover the backend guide's `GET /unanswered` row (commit e6666bd).
- Two dom test stubs (`new-chat.dom.test.tsx`, `documents.dom.test.tsx`) gained `counts` because `App` now reads `counts.open`.
- Optional per-tab dismissed-cap backend test from plan.md was not written.

## Verdict

PASS
