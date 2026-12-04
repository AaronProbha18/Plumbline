## Task
3.1 + 3.2 combined (approved): failing-first table-row test, then the pdfplumber switch, in one commit so every commit stays green.

## Scope
- Test `test_table_row_cells_on_one_line` (5 rows) added and run red on pypdf; evidence in `verification.md`.
- `pdf.py` uses `pdfplumber`; `pdfplumber` added, `pypdf` moved to the dev group (the blank-page test fixture still imports it).

## Files
`backend/tests/test_pdf_connector.py`, `backend/src/plumbline/connectors/builtin/pdf.py`, `backend/pyproject.toml`, `backend/uv.lock`, `openspec/changes/pdf-table-rows/{design,tasks,verification,plan}.md`

## Checks to run
`uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`, golden key-fact script (30/30).
