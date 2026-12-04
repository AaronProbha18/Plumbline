## Context

`connectors/builtin/pdf.py` reads pages with `pypdf.PdfReader`, strips control characters, drops empty pages, and takes the title from `/Title` metadata or the filename stem. Any exception becomes `ParseError`. The connector spike (synthetic fixtures) found pypdf keeps 0/4 table rows on one line, pdfplumber 4/4, both with 30/30 key facts on the right page. #26 (answer generation) targets the same PDF correctness baseline and is not merged.

## Decisions

### pdfplumber replaces pypdf (triage decision)

- **Choice**: `pdfplumber.open(BytesIO(data))`, `page.extract_text()` per page, `pdf.metadata.get("Title")` for the title. Keep the control-character strip, the empty-page drop and the catch-all `ParseError`.
- **Alternatives**: pypdf plus a table pass (rejected: we would write table detection that pdfplumber already has). pdfplumber's `extract_tables()` spliced into the page text (rejected for now: the spike reached 4/4 with plain `extract_text()`; add it only if the eval shows rows still split).
- **Why**: Smallest change the spike supports; the eval decides.
- **ADR**: none (connector-internal; the contract is unchanged)

### License review first

- UNVERIFIED - confirm by reading each package's metadata (`uv pip show` / PyPI): pdfplumber (believed MIT), pdfminer.six (believed MIT), pypdfium2 (believed Apache-2.0 / BSD-3-Clause). Task 1.1 records the result in `verification.md`; a copyleft license stops the change.

### Baseline from #26's runs, no pre-run (decision after rebase)

- **Choice**: The baseline is #26's two committed PDF runs (`answer-generation-format/agf-run1`, `agf-run2`; M1, judge `qwen2.5:7b`, threshold 0.3, top-k 5). They were made on code whose answering has not changed since. Only pdf q21 fails, in both. Task 2.1 records this and the premise check (q21 is a `Frame sizes | S, M, L` table row, flattened by pypdf); no new run.
- **Alternatives**: A fresh pre-run (rejected: about an hour, and it repeats data we have). The CPU-host summaries (rejected: different host).
- **Why**: Evals run on the M1 only. The committed per-question failure table already names the failing question.

### One post run (second only on a trigger), no DOCX run, pass rule on q21

- **Choice**: One PDF run after the parser change, on the M1 with `qwen2.5:7b`. A second run only if q21 is not answered with a citation, any other PDF question flips pass/fail against #26's runs, or faithfulness or abstention drops by more than #26's noise floor (0.034). One run is enough because the noise floor comes from #26's own pair of runs. The pass rule is "q21 answered with a citation, and no other PDF question regresses", with failure lists compared question by question, because the table-text change moves chunk boundaries for every PDF with a table. No correctness-rise threshold: the only possible rise is 0.033, below the faithfulness noise (0.931 vs 0.897).
- **DOCX**: not run; the change touches only the PDF connector. If it touches shared code, add a DOCX run.
- **If q21 still fails**: but the extracted `Frame sizes` row is on one line, record "parsing fix correct, remaining failure is the negation question". That is a useful result, not a failed change.
- **Gap, outside this change**: the golden set has no other table questions, so no eval can show more. Adding table questions is its own issue.

### Landing order with #26 (triage decision)

- **Choice**: No fixed order. The baseline is always taken at the commit this branch is rebased on, so whichever lands second compares against the first.

### The five rows are the definition of "kept together"

- **Choice**: "A table row's cells are kept together" means these five rows each have all their cells on one line: `Frame sizes | S, M, L` (q21's row, required), `Motor | 250 W rear hub motor`, error codes `E01` and `E04` (three cells each), and the widest row of the meeting-notes action table (`Head of People Operations | Draft the hiring plan for the new store | 31 August 2026`). They are in `test_table_row_cells_on_one_line`.
- **Why**: The connector spike's four rows were never committed, so these replace them; the spike fixtures no longer matter.
- **Gap**: the corpus has no table cell whose text wraps onto a second line, so wrapped cells are not covered.

## Interfaces

```python
# unchanged contract
class PdfConnector:
    def parse(self, data: bytes, filename: str) -> ParsedDocument: ...
```

## Data

none

## Risks / Open Questions

- Other PDFs (outside the corpus) may extract differently, for example multi-column layouts. The conformance kit and the eval are the checks; no extra layout handling here.
