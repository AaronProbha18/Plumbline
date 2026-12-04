## Task
3.3 Sample questions and safe text: with a faked model, index the samples, run the job, then ask each stored question through the chat and assert it is answered with citations; assert the job error text and stored questions match no `core.errors.INTERNALS` pattern.

## Scope
- Guides read: backend development guide (1.6, 8), `design.md` "Safe text", `eval-plan.md` "Measure".
- One new test file, no production code. `POST /documents/samples` indexes the four shipped PDFs (`evals/connectors/pdf/corpus`) through the real PDF connector with a deterministic fake embedding; `service.sweep` runs with a fake writer that asks one tagged question per numbered passage in the prompt; each stored question is sent to `POST /chat` (real retrieval, real recorder, a fake chat model that cites `[c1]`).
- The fake embedding gives a question about a passage that passage's vector (what a good model would do), so the test checks the pipeline and the threshold, not embedding quality. That part is the real-model run of 4.2.
- Job error text: a sweep whose model raises an exception with a Windows and a POSIX path, run through the real `InProcessJobRunner`.

## Not in scope
- Real-model quality (4.2), production changes.

## Files
| File | Change |
| --- | --- |
| `backend/tests/test_starter_questions_samples.py` | new, db tests |

## Tests
- Samples: 4 documents, submit once, sweep result `documents == 4`, `kept == len(stored) > 0`, at most 3 per document, every stored question: no INTERNALS match, chat event stream has no `abstain` and a non-empty `citations`.
- Failed job: state `failed`, error `job failed`, no INTERNALS match.

## Checks to run
- `cd backend && uv run ruff check . && uv run ruff format --check . && uv run python -m pytest -q -rs`
- `uvx pre-commit run --files <changed files>`

## Risks / Questions
- The fake chat model always cites, so "answered with citations" is decided by retrieval and the threshold, which is what a stored question must survive.
