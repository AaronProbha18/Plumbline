## 1. Dependency

- [ ] 1.1 Check the licenses of pdfplumber and every package it adds (pdfminer.six, pypdfium2, others in the lock diff); record them in `verification.md`. Stop and report if any is copyleft.

## 2. Baseline

- [ ] 2.1 Rebase on `main`. If #26 has merged with a variation figure, run the PDF and DOCX evals once; otherwise run the PDF eval twice and the DOCX eval once. Record metrics, run-to-run variation and the failing PDF question ids in `verification.md`. No code changes.

## 3. Connector

- [ ] 3.1 Unit test (failing first): on the corpus table pages, each of the 4 spike rows' cells appear on one line.
- [ ] 3.2 Switch `pdf.py` to pdfplumber, keeping sections, locator, title rule, control-character strip and `ParseError`; add `pdfplumber`, remove `pypdf` if no other import remains. Tests: 3.1 passes, 30/30 golden key facts on their supporting pages, every corrupt file raises `ParseError`, conformance kit passes.

## 4. Eval and docs

- [ ] 4.1 Run the PDF and DOCX evals per `eval-plan.md`; commit summaries under `evals/baselines/pdf-table-rows/`; record results against the 2.1 baseline and the previously failing questions that now pass in `verification.md`.
- [ ] 4.2 `docs/guides/connector-development-guide.md`: name pdfplumber as the PDF parser and note that table rows are kept on one line.
