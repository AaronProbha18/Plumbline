## Task
3.3 Strip pdfplumber's literal `(cid:N)` tokens (bullets) from page text the same way control characters are stripped (removed, not replaced), so the text matches what pypdf produced. Corpus-wide test (failing first, output kept in `verification.md`): no `(cid:` and no control characters in any section of any corpus PDF. Record a before/after text diff of the corpus that shows only the 9 `(cid:127)` removals, the golden key-fact check (30/30) and a clean full backend suite.

## Scope
- `pdf.py`: extend the existing `_CONTROL` regex so it also removes `\(cid:\d+\)`, in the same `sub` call. One regex alternative, no new function.
- Test `test_corpus_text_has_no_pdf_artefacts` in `backend/tests/test_pdf_connector.py`: parse every `*.pdf` in `evals/connectors/pdf/corpus/` (not `corrupt/`) and assert no section contains `(cid:` or a control character other than `\t` and `\n` (the strip's own set).
- Evidence, from scripts kept outside the repo, output pasted into `verification.md`:
  1. Run the new test **before** the fix; keep the failing output (the 9 occurrences).
  2. Extract all corpus text with `pdf.py` before the fix and after it into two files; `diff` them. The diff must show only the 9 `(cid:127)` removals (meeting-notes p. 3: 2, returns-policy p. 2: 4, trail-ebike-manual p. 2: 3) and nothing else. Paste the diff.
  3. Golden key-fact check on the fixed text: expect 30/30; paste the output.
  4. Full backend suite with Postgres up (`docker compose up -d db`) and `uv sync --locked --extra ollama`.
- Edge case already recorded in `design.md`: a document with the literal text `(cid:12)` loses it; accepted.
- Guides read: backend and connector development guides.

## Not in scope
- Replacing the token with a bullet; any other cleanup of pdfplumber output.
- Re-running the eval: the final code is deliberately not evaluated end to end, and the text diff bounds the risk.
- `uv.lock`, other connectors.

## Files
| File | Change |
| --- | --- |
| `backend/src/plumbline/connectors/builtin/pdf.py` | Regex also removes `(cid:N)` |
| `backend/tests/test_pdf_connector.py` | Add the corpus-wide artefact test |
| `openspec/changes/pdf-table-rows/verification.md` | Failing output, diff, key-fact output, suite result |

## Tests
- Spec scenario "PDF text has no pdfplumber artefacts": red before (9 hits), green after. The existing table-row, golden and conformance tests keep passing.

## Checks to run
```bash
cd backend
uv run python -m pytest tests/test_pdf_connector.py -q    # red first, then green
# before/after corpus text diff (script outside the repo), then:
# golden key-fact script -> 30 / 30
docker compose up -d db && uv sync --locked --extra ollama
uv run python -m pytest -q -rs
uv run ruff check . && uv run ruff format --check .
```

## Risks / Questions
- A literal `(cid:N)` in a real document is removed (accepted, in `design.md`).
- Other pdfminer artefacts, if any, are not handled and are out of scope.
- Commit by file name, never `git add -A`; no co-author trailer.
