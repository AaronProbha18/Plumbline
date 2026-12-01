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

### Fresh baseline at the current commit (triage decision)

- **Choice**: Before changing the parser, run the PDF eval at the current commit with the baseline models and threshold 0.3, and record failing question ids from the run's detailed output.
- **Why**: The committed summaries have no per-question results, and #26 may land first and move the baseline.
- UNVERIFIED - confirm by reading the eval runner: whether it writes per-question results. If not, the baseline task records them from its detailed report, without changing the runner.

### One pre run, one post run (revised at triage)

- **Choice**: One PDF run before the parser change and one after, on the same machine; one DOCX run after. Variation is #26's figure if merged, otherwise 0.10 (the PDF correctness spread between the committed `post-rename` and `windows-cpu` summaries).
- **Alternatives**: Two pre runs to measure variation (rejected: about an hour per run for a figure #26 will measure). Reusing `post-rename` as the baseline (rejected: no per-question ids, and a different host).
- **Premise check**: The committed summaries show PDF ahead of DOCX (0.833 / 0.733 vs 0.667), unlike the 7.4 run the issue cites. Task 2.1 stops the change if the pre run's failing PDF questions are not mostly table questions.

### Landing order with #26 (triage decision)

- **Choice**: No fixed order. The baseline is always taken at the commit this branch is rebased on, so whichever lands second compares against the first.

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
