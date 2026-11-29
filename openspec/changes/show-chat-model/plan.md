## Task
1.1 `/health` returns `chat_model` (the `PLUMBLINE_LLM` value, or `null` when unset or empty); update `test_health.py` and the `/health` assertion in `test_ui_mount.py`; document the field wherever the docs list `/health`.

## Scope
- Add `chat_model` to `/health` in `app.py`. Guides read: backend-development-guide.
## Not in scope
- Frontend; any other route.

## Files
| File | Change |
| --- | --- |
| backend/src/plumbline/api/app.py | `/health` returns `chat_model` |
| backend/tests/test_health.py | set / unset / empty cases |
| backend/tests/test_ui_mount.py | two `/health` assertions include `chat_model` |

## Tests
- Health reports the model: set, unset, empty.

## Checks to run
- `cd backend && uv run ruff check . && uv run ruff format --check . && uv run pytest tests/test_health.py tests/test_ui_mount.py tests/test_boundaries.py`

## Risks / Questions
- Docs: grep of docs/ and READMEs finds no place that lists `/health`, so no doc edit.
