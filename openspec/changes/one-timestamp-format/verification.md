## Checks Run

All run in this session, branch `refactor/130-one-timestamp-format`, Postgres container `plumbline-db-1` up (healthy), so `db` tests ran.

| Command | Result |
| --- | --- |
| `uv run ruff check .` (backend/) | All checks passed |
| `uv run ruff format --check .` (backend/) | 141 files already formatted |
| `uv run python -m pytest -q -rs` (backend/) | 584 passed, 1 skipped in 186.52s. Skip: `tests/test_models.py:67`, needs Ollama (`llm` marker) |
| `python scripts/check_links.py` | links ok (347 files) |
| `openspec validate one-timestamp-format` | valid |
| `openspec validate --all` | 21 passed, 0 failed |
| `grep -rniE "::date\|date_trunc\|current_date\|AT TIME ZONE" backend/src backend/migrations backend/tests --include=*.py --include=*.sql` | no matches (exit 1): task 1.4 day-boundary check holds, so the PR does not need the "last N days counts UTC days" note |
| OpenAPI contract (`test_openapi_contract.py`, inside the full run) | passes; fixture unchanged (no fixture diff in the branch) |

Not run: drift check (no `db-change` label, no Alembic revision). Frontend suite (no frontend change).

## Scenario Coverage

| Spec scenario | Test |
| --- | --- |
| Any timestamp field | Raw `datetime` fields: Pydantic default, bodies compared in `tests/test_response_bytes.py`; the two changed fields are pinned by the two rows below and the quality row. No test asserts `Z` on documents, unanswered or jobs by name (they were already `Z` before this change). |
| Conversation updated_at | `tests/test_conversations_api.py::test_updated_at_is_utc_with_z` |
| Fractional seconds kept | `tests/test_quality_service.py::test_utc_z` (`.123`, `.123456`, `.000000` cases) |
| Old summary with an offset | `tests/test_quality_api.py::test_run_at_is_utc_with_z` (fixture `both_pass.json` stays `+00:00`) and `tests/test_quality.py::test_both_pass` |
| Unparsable or naive timestamp | `tests/test_quality_service.py::test_utc_z` (naive, `"yesterday"`) and `tests/test_quality_api.py::test_unparsable_started_at_is_sent_as_stored` |
| New run | `tests/test_runner.py::test_summary_is_small_and_shareable` (summary and report `started_at` end in `Z`) |

Also covered, not a spec scenario: `tests/test_pool.py::test_pooled_connections_use_utc` (task 1.4). It sets `PGOPTIONS=-c TimeZone=Asia/Kolkata` and asserts the pooled connection reports `UTC`; the implementer reported it fails with the `db.py` change stashed (not re-run here).

### Why an explicit `options` beats `PGOPTIONS`

The pool test relies on libpq using environment variables only as defaults for parameters not set explicitly. Source: PostgreSQL docs, libpq "Environment Variables" (https://www.postgresql.org/docs/current/libpq-envars.html). The rule was supplied by the reviewer; that page was not fetched in this session.

## Eval Results

N/A per eval-plan (no retrieval, prompt, graph, model or judge change).

## Deviations

- Task 1.1 changed `tests/test_conversations_service.py`, which tasks.md did not list. The service now returns a `datetime`, so those tests compare a `datetime` (`WHEN`) instead of a string (`WHEN_ISO`, removed); one test was renamed because its old name (`..._with_offset_iso_...`) became false. The 1.1 commit was amended (2298126 -> 511ab41) to keep it green; nothing was pushed.
- Task 1.2 changed `tests/test_quality.py::test_both_pass` to expect `Z`; tasks.md did not list it.
- Design gaps filled: `-00:00` is treated as a zero offset and becomes `Z`; lowercase `z` is rejected by `fromisoformat` and returned as stored.
- Task 2.1: the backend guide note has one sentence beyond the task text ("Do not format one with `.isoformat()` in a service; that writes `+00:00`.").
- Otherwise none. `site/` is gitignored and untracked; not touched.

## Verdict

PASS
