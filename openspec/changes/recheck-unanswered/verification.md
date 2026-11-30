## Checks Run

All run in this session, 2026-11-30, on branch `feat/61-recheck-unanswered` at `63bbfb5` (re-run in full after the last two refactor commits).

| Command | Result |
| --- | --- |
| `uv run ruff check .` (backend/) | All checks passed |
| `uv run ruff format --check .` (backend/) | 71 files already formatted |
| `uv run python -m pytest -q` (backend/; Windows trampoline workaround per AGENTS.md) | 308 passed, 1 skipped |
| `npm run lint` (frontend/) | oxlint clean |
| `npm run build` (frontend/) | built OK (chunk-size warning only) |
| `npm test` (frontend/) | 45 files, 372 tests passed |
| `openspec validate recheck-unanswered`; `openspec validate --all` | valid; 17 passed, 0 failed |
| `python scripts/check_links.py` | links ok (222 files) |
| `uv run python -m pytest -q` (datamodel/) | 46 passed, 4 skipped |
| Drift check: Alembic head vs `tools/ddl.py` schema, then `tools/drift.py` (`PLUMBLINE_EMBEDDING_DIM=8`, throwaway databases in the Docker Postgres, `psql` run through `docker exec`) | `no drift`, exit 0. CI `plumbline-drift` still runs on the PR. |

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
- Frontend not viewed in a browser by Claude. Backend flow exercised live through the Vite proxy with local Ollama (`llama3.1:8b`): the sample upload marked all 7 open rows, one re-check resolved citing the new document, one stayed unanswered with its mark cleared. The user then viewed the UI in a browser (light and dark mode) and reported it all good (REVIEW.md "Look at it"); Claude did not see it.
- `datamodel/tests/test_plumbline_model.py` COLUMNS list updated to include the new columns (required by the new model).
- No `mkdocs build --strict` run (mkdocs not installed); no new links added.

## Verdict

PASS. The "Look at it" browser check was done by the user, who reported it all good. The CI `plumbline-drift` job still has to go green on the PR.
