Issue: #150

## Why

Committed eval baselines keep only per-connector metrics, so a change cannot be compared with an earlier run question by question (found in #80: #26's baselines have no per-question faithfulness). The summary also records `report` as the path passed on the command line, which can be absolute and would put a home directory into a committed baseline.

## What Changes

- `evals/runner.py`: each connector entry in the summary gains `per_question`, a list of `{id, correct, faithful, abstained}` projected from the scored questions, in golden-set order. Values are the scorer's own (`evals/scoring.py`): `abstained` always true/false; `correct` null for an unanswerable question, false for an answerable one that was abstained; `faithful` null when abstained. No answer text, citations or retrieval data. `questions` stays the count.
- `report` in the summary becomes `report_path.name`: the file name that identifies the run's full report, never a path. The failed-run summary (`NO_GATE_RESULT`, exit 2) has no `report` today and is unchanged.
- Tests: `test_summary_lists_per_question_flags_in_golden_order` asserts each `per_question` entry has exactly the four keys, in order; `test_summary_is_small_and_shareable` still asserts the summary has no `"answer"`; no byte cap (none exists today; entries are fixed-shape). A run with an absolute `--report` writes `report` as the bare file name. A `GET /quality` byte case reads a summary with `per_question` and returns the same body as without it.
- Existing baselines are left as they are; their full reports are not committed, so they cannot be backfilled.

## Confirmed Low-Risk

Eval output format only: scoring, the judge, gates, retrieval, prompts, connectors, the API contract and persistence are unchanged. `GET /quality` reads named summary keys only, and a byte case proves its body is unchanged.

## Impact

- `backend/src/plumbline/evals/runner.py`
- `backend/tests/test_runner.py`, `backend/tests/test_response_bytes.py`, a new fixture in `backend/tests/fixtures/quality/`
- `docs/architecture/overview.md` "Evaluate" flow, if it lists the summary's fields
