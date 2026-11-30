## Checks Run

All run in this session, 2026-11-30, on branch `feat/61-recheck-unanswered` at `da388f4`.

| Command | Result |
| --- | --- |
| `uv run ruff check .` (backend/) | All checks passed |
| `uv run ruff format --check .` (backend/) | 71 files already formatted |
| `uv run python -m pytest -q` (backend/; Windows trampoline workaround per AGENTS.md) | 308 passed, 1 skipped |
| `npm run lint` (frontend/) | oxlint clean |
| `npm run build` (frontend/) | built OK (chunk-size warning only) |
| `npm test` (frontend/) | 45 files, 372 tests passed |
| `openspec validate recheck-unanswered` | valid |
| Drift check: Alembic head vs `tools/ddl.py` schema, then `tools/drift.py` (`PLUMBLINE_EMBEDDING_DIM=8`, throwaway databases in the Docker Postgres, `psql` run through `docker exec`) | `no drift`, exit 0. CI `plumbline-drift` still runs on the PR. |
| `uv run ruff check .`, `ruff format --check .`, `python -m pytest -q` (backend/, re-run after the `_threshold` helper) | clean, clean, 308 passed, 1 skipped |

## Scenario Coverage

| Spec scenario | Test |
| --- | --- |
| Upload marks rows, removes none | `backend/tests/test_unanswered.py::test_upload_marks_rows_and_removes_none` |
| Now answered | `backend/tests/test_unanswered_api.py::test_recheck_cited_answer_resolves_and_hides`; UI: `unanswered.dom.test.tsx` "Re-check on a row now answered removes it and says which document answered" |
| Still not answered | `test_unanswered_api.py::test_recheck_refusal_keeps_the_row_and_clears_the_mark` (count unchanged); UI: "Re-check on a row still not answered keeps it and the mark clears" |
| Nothing recorded | `_tallies(db) == before` asserted in the cited and refusal re-check tests; 503 test asserts nothing written |
| One at a time with progress | `unanswered.dom.test.tsx` "Re-check all goes one at a time in list order and announces progress" (max concurrency 1); continue-on-error and unmount-abort tests alongside. "Person can keep using the app" has no dedicated test: only the row buttons are disabled, nothing app-wide is blocked. |
| Resolving document deleted | `test_unanswered.py::test_resolved_group_hidden_until_a_newer_failure` |
| Keyboard and contrast | Accessible names and disabled state: `UnansweredPage.test.tsx` ("named Re-check button", Re-check all); live region: dom test above; `shell/a11y.test.tsx` covers `UnansweredPage.tsx` for focus-visible outlines and token-only colours. Contrast: the new controls use only existing token pairs (`foreground/background`, `destructive/background`, the outline button), all in `design-tokens.test.ts` `PAIRS`; no new pair was added. |

## Eval Results

N/A per eval-plan (answer pipeline, retrieval, prompts unchanged).

## Deviations

- Added a page notice naming the resolving document on a successful re-check (design left it open).
- Re-check all covers the open rows listed (capped by the existing list limit).
- Frontend not exercised in a real browser this session; jsdom tests, lint and build only.
- `datamodel/tests/test_plumbline_model.py` COLUMNS list updated to include the new columns (required by the new model).
- No `mkdocs build --strict` run (mkdocs not installed); no new links added.

## Verdict

PASS. Not done: the UI has not been viewed in a browser in light and dark mode (REVIEW.md "Look at it"); a person must do that before merge.
