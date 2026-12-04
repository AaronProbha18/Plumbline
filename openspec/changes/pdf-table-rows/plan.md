## Task
4.2 `docs/guides/connector-development-guide.md`: name pdfplumber as the PDF parser and note that table rows are kept on one line.

## Scope
- One short paragraph in the guide's intro, right after "PDF and DOCX ship built in" paragraph (line 4-6): the built-in PDF connector reads pages with pdfplumber and keeps each table row's cells on one line of the page text, so a connector for another format should do the same for tables where its parser allows.
- Nothing else in the guide changes. Guides read: this one; AGENTS.md workflow rule 7 (docs follow behaviour).

## Not in scope
- `docs/architecture/overview.md` (names no PDF library; checked with grep), README, any code.
- A new section on tables.

## Files
| File | Change |
| --- | --- |
| `docs/guides/connector-development-guide.md` | Add the paragraph |

## Tests
- Wording check only: the claim matches `design.md` and `test_table_row_cells_on_one_line`; no unverified pdfplumber behaviour is stated beyond the five tested rows (say "keeps table rows on one line" for the tested layouts, not for all PDFs).

## Checks to run
```bash
grep -rn -i pypdf docs README.md AGENTS.md   # expect no hits
pre-commit hooks on commit (typos, line endings)
```

## Risks / Questions
- Layouts outside the corpus (multi-column, wrapped cells) are untested; the sentence must not promise them.
