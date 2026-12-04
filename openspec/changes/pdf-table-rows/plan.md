## Task
3.1 Unit test (failing first): on the corpus table pages, each of the 4 spike rows' cells appear on one line.

## Scope
- One parametrised test in `backend/tests/test_pdf_connector.py`: parse `trail-ebike-manual.pdf` with the current (pypdf) connector and assert that all cells of each chosen row appear on one line of the section text.
- Rows (**assumption**: the design names "4 spike rows" without listing them and the spike fixtures are not in the repo; these 4 come from the corpus table pages):
  1. p. 1 Specifications: `Frame sizes` + `S, M, L` (q21's row)
  2. p. 1 Specifications: `Motor` + `250 W rear hub motor`
  3. p. 2 Error codes: `E01` + `Motor overheated` + `Stop riding and let the motor cool for 15 minutes`
  4. p. 2 Error codes: `E04` + `Battery not detected` + `Remove and reinsert the battery`
- Check: the test must **fail** on the current code (pypdf puts each cell on its own line, seen in the 2.1 read), and is committed failing-first only within the task run; it passes after 3.2. Guides read: backend and connector development guides.

## Not in scope
- Changing `pdf.py`, adding pdfplumber (3.2).
- Other corpus PDFs (handbook, returns policy, meeting notes) and their tables.

## Files
| File | Change |
| --- | --- |
| `backend/tests/test_pdf_connector.py` | Add `test_table_rows_on_one_line` (parametrised, 4 rows) |

## Tests
- Spec scenario "Table rows on one line". Expected now: 4 failures. If any row already passes on pypdf, the row is not a flattened one: replace it and report.

## Checks to run
```bash
cd backend
uv run pytest tests/test_pdf_connector.py        # the new test fails, the rest pass
uv run ruff check . && uv run ruff format --check .
```

## Risks / Questions
- **The 4 spike rows are unnamed in the artifacts.** Confirm the four above, or name yours.
- A red test cannot be committed on its own if pre-commit/CI runs pytest per commit. The loop commits per task, so I'd commit 3.1 together with 3.2's fix unless you want the red commit (**decision needed**).
