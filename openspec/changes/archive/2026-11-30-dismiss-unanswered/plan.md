## Task
4.1 `docs/architecture/overview.md`: replace "the Unanswered list has no table of its own" with the new table, and record the key and the dismissal note under OQ-ANSWERS-001.

## Scope
- Overview: new table row, replaced no-table sentence, list flow (id, dismissed), new dismiss/restore flow, module map and diagram routes, OQ-ANSWERS-001 sentence. Guide docs were updated in earlier tasks.

## Not in scope
- Code.

## Files
| File | Change |
| --- | --- |
| docs/architecture/overview.md | as above |

## Tests
- Link check test and openspec validate; mkdocs build --strict if installed.

## Checks to run
- `uv run python -m pytest tests/test_check_links.py tests/test_old_names.py`; `openspec validate --all`; `mkdocs build --strict`

## Risks / Questions
- none
