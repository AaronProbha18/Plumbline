## Task
1.3 `GET /quality` unchanged: add `tests/fixtures/quality/with_per_question.json` (a copy of `with_counts.json` plus `per_question`) and a byte case asserting its body equals the `with_counts` body. Update `docs/architecture/overview.md` if its "Evaluate" flow lists the summary's fields; `python scripts/check_links.py` passes.

## Scope
- New fixture: `with_counts.json` plus `per_question` (3 entries per connector, matching `questions: 3`).
- New byte case in `test_response_bytes.py`: bodies of `with_counts` and `with_per_question` are equal.
- Overview "Evaluate" flow step 4 says only "Write the JSON report"; it lists no summary fields, so no docs edit.
- Guides read: backend development guide (2.5 already says every other summary field is never returned).

## Not in scope
- Any change to `features/quality/service.py` (it reads named keys only); other docs.

## Files
| File | Change |
| --- | --- |
| `backend/tests/fixtures/quality/with_per_question.json` | new |
| `backend/tests/test_response_bytes.py` | add `test_quality_ignores_per_question` |

## Tests
- Spec "Shareable summary" via the proposal's byte case: same `GET /quality` body with and without `per_question`, and no `per_question` in it.

## Checks to run
- `uv run python -m pytest tests/test_response_bytes.py tests/test_quality.py tests/test_quality_api.py` (from backend/)
- `uv run ruff check . && uv run ruff format --check .`
- `python scripts/check_links.py` (repo root)
- `uvx pre-commit run --files <changed files>`

## Risks / Questions
- none
