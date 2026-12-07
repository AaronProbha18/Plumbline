## Task
1.1 `per_question` in each connector entry of the summary. Tests in `test_runner.py`: every scored question appears once, in golden-set order, with exactly `id`, `correct`, `faithful`, `abstained`; an unanswerable question has `correct: null`; an abstained question has `faithful: null` and, if answerable, `correct: false`; the summary has no `"answer"`; `questions` is still the count.

## Scope
- Add `per_question` to each connector entry in the summary, projected from the scored questions `r["questions"]` (already in golden order) with keys `id`, `correct`, `faithful`, `abstained`.
- Read `docs/guides/backend-development-guide.md` (2.5, 8) before planning.

## Not in scope
- `report` file name (1.2), `/quality` fixture and byte case (1.3), baselines, scoring.

## Files
| File | Change |
| --- | --- |
| `backend/src/plumbline/evals/runner.py` | add `per_question` list comprehension to each connector summary entry |
| `backend/tests/test_runner.py` | extend `test_summary_is_small_and_shareable`; add a test with an LLM that also abstains on one answerable question |

## Tests
- Spec "Flags per question": summary `per_question` has ids equal to golden order, exactly four keys, unanswerable `correct` null, abstained answerable `faithful` null and `correct` false, an answered one has booleans.
- Spec "No text in the summary": existing `"answer"` assertion stays; `questions` equals 40.

## Checks to run
- `uv run python -m pytest tests/test_runner.py` (from backend/)
- `uv run ruff check . && uv run ruff format --check .`
- `uvx pre-commit run --files <changed files>`

## Risks / Questions
- none
