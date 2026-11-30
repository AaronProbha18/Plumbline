## Checks Run

| Command | Result |
| --- | --- |
| `uv run ruff check .` (backend/) | All checks passed |
| `uv run ruff format --check .` (backend/) | 69 files already formatted |
| `uv run python -m pytest -q` (backend/, db up) | 268 passed, 1 skipped. First run with Postgres down: 3 failed in test_chat_api (connection timeout), 0 after `docker compose up -d db` |
| `npm run lint` (frontend/) | oxlint clean |
| `npm run build` (frontend/) | built; chunk-size notice only |
| `npm test` (frontend/) | 44 files, 325 passed (includes the new --success/--card contrast pairs, both themes) |
| `openspec validate show-chat-model` | valid |

`db-change` / `answer-quality-change`: not applicable.

## Scenario Coverage

| Spec scenario | Test |
| --- | --- |
| Footer shows the configured model | `Sidebar.test.tsx` "shows the model id above the Docs link"; `health.test.ts` |
| Model shown as configured | `Sidebar.test.tsx` "marks the model as configured" |
| No model name available | `Sidebar.test.tsx` "shows nothing when there is no model, or the request failed"; `health.test.ts` null and failure cases |
| Health reports the model | `test_health.py::test_health_reports_chat_model` (set, empty, unset); `test_ui_mount.py` |

## Eval Results

N/A per eval-plan.

## Deviations

- `useChatModel` hook in `frontend/src/shell/health.ts` and an optional `chatModel` prop through AppShell/SidebarDrawer/Sidebar (Sidebar tests render statically).
- `test_ui_mount.py` asserts `status == "ok"` only, so it does not depend on `PLUMBLINE_LLM`.
- No docs list `/health`, so no docs edit.
- Task 2.3 (user request): Sidebar restyled to the App Shell design, with a Configured status dot (configured, not probed). Added a `--success` token and card contrast pairs; proposal and spec updated. All checks above re-run after the last change.
- Light/dark visual check from REVIEW.md not yet done; left to the user.

## Verdict

PASS
