## Task
2.1 `features/starter_questions/service.py`: passage selection (ordinal 0 plus evenly spaced, up to 4) and `parse_questions` (pure). Unit tests: passage picks for 1, 3, 4 and 20 chunks; tags outside the sent numbers dropped; a question copied from a passage dropped; a question over 300 characters dropped (the table's CHECK is a safety net, never what fails a job); untagged and empty lines dropped; at most 3 kept.

## Scope
- Guides read: `docs/guides/backend-development-guide.md` (sections 1, 5, 6, 8; `design.md` "One call per document, numbered passages"). No database, model or HTTP in this task.
- New package `features/starter_questions/` with an `__init__.py` docstring and `service.py` holding two pure functions:
  - `pick_passages(n: int) -> list[int]`: 0-based chunk positions (ordinal order) to send: `0`, then `i * n // 4` for `i = 1..3`, deduplicated, ascending. Integer division, not `round` (banker's rounding shifts the spacing unpredictably); `3n // 4 < n`, so no position is out of range for n >= 1. The tests pin: n=0 -> `[]`, n=1 -> `[0]`, n=2 -> `[0, 1]`, n=3 -> `[0, 1, 2]`, n=4 -> `[0, 1, 2, 3]`, n=10 -> `[0, 2, 5, 7]`, n=20 -> `[0, 5, 10, 15]`.
  - `parse_questions(reply: str, passages: list[str]) -> list[tuple[int, str]]`: one question per line, tag `[k]` at the end of the line (k is the 1-based number the prompt gives the passage). Strips a leading bullet or `1.`/`1)` numbering. Drops: lines without a trailing tag; tag not in `1..len(passages)`; empty question; over 300 characters after stripping; question found in any passage word for word, defined as: the normalised question (lower-cased, whitespace collapsed) is a substring of a normalised passage; a repeat of an earlier question in the same reply, compared the same normalised way (the first is kept). Keeps the first 3 in reply order. Returns `(index into passages, 0-based, question)`.
- `MAX_QUESTIONS = 3` and `MAX_LENGTH = 300` as module constants (the 300 mirrors the table CHECK; a test asserts a 300-character question is kept and 301 is dropped).

## Not in scope
- The prompt text, the model call, fetching chunks, the retrieval check (2.2); the sweep and registration (2.3).

## Files
| File | Change |
| --- | --- |
| `backend/src/plumbline/features/starter_questions/__init__.py` | new, one-line docstring |
| `backend/src/plumbline/features/starter_questions/service.py` | new: `pick_passages`, `parse_questions`, two constants |
| `backend/tests/test_starter_questions_service.py` | new, no database, no fixtures |
| `backend/src/plumbline/features/starter_questions/schemas.py` | new, docstring only: the boundary tests need a `schemas.py` for every package in `FEATURE_PACKAGES`; 3.2 fills it (found at execute) |
| `backend/tests/test_boundaries.py` | `"starter_questions"` added to `FEATURE_PACKAGES` (rule from #97: a service without a repo may not import `psycopg`) |
| `openspec/changes/starter-questions/specs/starter-questions/spec.md` | one sentence: repeats in a reply are stored once |
| `openspec/changes/starter-questions/design.md` | `round(i * n / 4)` becomes `i * n // 4` |

## Tests
Spec scenario "Untrusted passage tag" is the one this task covers; the rest of the spec's scenarios belong to 2.2 onward.
- `pick_passages`: parametrized for n = 0, 1, 2, 3, 4, 10, 20 (values above); never returns a position `>= n`; at most 4.
- `parse_questions`, one test per rule, each with a reply that also contains one valid line so the test shows only the bad line goes: tag outside `1..len` (0 and len+1), non-numeric tag, no tag; question copied from a passage (also with different case and spacing); 301 characters dropped, 300 kept; empty question (`" [1]"`); bulleted and numbered lines are cleaned; a repeated question (different case or spacing) is kept once and the next distinct one takes its slot; a model that repeats one question 5 times yields 1; more than 3 valid lines keeps the first 3; the returned index is 0-based (tag `[1]` -> `0`, `[2]` -> `1`).
- `test_boundaries.py` passes with the new package (shows the new rule covers `service.py`).
- Red first: write the tests, see the import fail, then add the module.

## Checks to run
- `cd backend && uv run python -m pytest tests/test_starter_questions_service.py tests/test_boundaries.py -q -rs`
- `cd backend && uv run ruff check . && uv run ruff format --check .`
- `cd backend && uv run python -m pytest -q`
- `uvx pre-commit run --files <changed files>`

## Risks / Questions
- The tag format `[k]` at the end of the line is my choice; `design.md` says only "ending with its passage tag". 2.2's prompt must ask for exactly this. A model that tags `(2)` or `Passage 2` has its lines dropped, which shows up as a low kept share in the M1 run (4.2), not as a failure.
- Returning a 0-based index differs from the 1-based tag in the prompt; the conversion happens once, here, so 2.2 indexes its passage list directly.
- Passages are numbered from 1 in the prompt (2.2). The passage-copy check is a substring test, so a very short passage could drop a legitimate short question that happens to be contained in it. Low risk (a question is a sentence ending in `?`, a passage that short is not a useful source); noted, not handled.
