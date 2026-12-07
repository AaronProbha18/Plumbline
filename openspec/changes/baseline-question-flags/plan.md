## Task
1.2 `report` is `report_path.name`. Test: a run with an absolute `--report` under `tmp_path` writes `report` equal to the bare file name, with no `/` or `\`.

## Scope
- In `runner.run`, set summary `report` to `report_path.name`.
- Read `docs/guides/backend-development-guide.md` before planning.

## Not in scope
- The NO_GATE_RESULT summary (has no `report`, unchanged); the console `report:` print line; `/quality` (1.3).

## Files
| File | Change |
| --- | --- |
| `backend/src/plumbline/evals/runner.py` | `report=str(report_path)` -> `report=report_path.name` |
| `backend/tests/test_runner.py` | assert `report` in the summary of a run with absolute `report_path` (`_run` already passes `tmp_path / "report.json"`) |

## Tests
- Spec "Report as a file name": `_summary(report)["report"] == "report.json"` and no `/` or `\`. Extend the new-style summary test rather than a new run (each run costs ~3s).

## Checks to run
- `uv run python -m pytest tests/test_runner.py` (from backend/)
- `uv run ruff check . && uv run ruff format --check .`
- `uvx pre-commit run --files <changed files>`

## Risks / Questions
- none
