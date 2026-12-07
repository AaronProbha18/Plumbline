## Checks Run

All run this session, from `backend/` unless noted.

| Command | Result |
| --- | --- |
| `uv run python -m pytest -q` (full suite) | 627 passed, 1 skipped |
| `uv run ruff check .` | All checks passed |
| `uv run ruff format --check .` | 143 files already formatted |
| `openspec validate baseline-question-flags` | valid |
| `python scripts/check_links.py` (repo root) | links ok (376 files) |
| Not run: frontend checks, `mkdocs build --strict` | untouched / no docs edited |

No `answer-quality-change` or `db-change` label: no eval run and no drift check needed.

**Mutation checks** (revert one line, watch the test fail, restore with `git checkout`; tree clean afterwards):

| Mutation | Test | Result |
| --- | --- | --- |
| `"correct": q["correct"]` -> `True` in `evals/runner.py` | `test_summary_lists_per_question_flags_in_golden_order` | FAILED |
| `report=report_path.name` -> `str(report_path)` | `test_summary_is_small_and_shareable` | FAILED |
| `/quality` entry also returns `per_question` (service + schema) | `test_quality_ignores_per_question` | FAILED |

Unmutated, the same three tests: 3 passed.

**Summary size.** `test_summary_is_small_and_shareable` has no size cap, so none was exceeded or changed. Size before: 0.9–1.6 KB per committed summary. Now: each `per_question` entry is about 100 bytes at `indent=2`, so about 4 KB per 40-question connector. A pdf + docx summary should be about 9 KB. Estimated from the entry shape, not measured on a real run.

## Confirms

| Scenario (`specs/answer-evaluation/spec.md`) | Test |
| --- | --- |
| Flags per question | `test_summary_lists_per_question_flags_in_golden_order` (golden order, exact keys, null rules, `questions` count) |
| No text in the summary | `test_summary_is_small_and_shareable` (`"answer"` absent) |
| Report as a file name | `test_summary_is_small_and_shareable` (absolute `--report`, `report == "report.json"`, no `/` or `\`) |
| `GET /quality` unchanged (proposal) | `test_quality_ignores_per_question` (byte equality with `with_counts`) |

Existing baselines under `evals/baselines/` are untouched.

## Deviation

- The proposal's test wording was changed to match the code: the four-key assertion lives in the new `test_summary_lists_per_question_flags_in_golden_order`, not in `test_summary_is_small_and_shareable`.
- The absolute-path `report` assertion extends the existing test; `_run` already passes an absolute `tmp_path`, so no separate run was added.
- Issue #150's "Decisions" section was edited to the same wording.
- After the review, the new test's row checks were folded into one expected-list comparison. Re-run: `tests/test_runner.py` 13 passed, ruff check and format clean, and the `correct` mutation still fails the test.
