## 1. Dependency

- [ ] 1.1 Check the licenses of pdfplumber and every package it adds (pdfminer.six, pypdfium2, others in the lock diff); record them in `verification.md`. Stop and report if any is copyleft.

## 2. Baseline

- [ ] 2.1 Rebase on `main` and run the PDF eval once on the machine that will do the post-change run. Record its metrics and the failing PDF question ids in `verification.md`. **Premise check:** if the failing questions are not mostly table questions (q16, q23, e-bike specifications, meeting action owners), stop and report before task 3.1. No code changes.

## 3. Connector

- [ ] 3.1 Unit test (failing first): on the corpus table pages, each of the 4 spike rows' cells appear on one line.
- [ ] 3.2 Switch `pdf.py` to pdfplumber, keeping sections, locator, title rule, control-character strip and `ParseError`; add `pdfplumber`, remove `pypdf` if no other import remains. Tests: 3.1 passes, 30/30 golden key facts on their supporting pages, every corrupt file raises `ParseError`, conformance kit passes.

## 4. Eval and docs

- [ ] 4.1 Run the PDF eval once and the DOCX eval once per `eval-plan.md`; commit both summaries and the 2.1 summary under `evals/baselines/pdf-table-rows/`; record PDF results against 2.1, DOCX against `rename-to-plumbline/windows-cpu.summary.json`, and the previously failing questions that now pass, in `verification.md`.
- [ ] 4.2 `docs/guides/connector-development-guide.md`: name pdfplumber as the PDF parser and note that table rows are kept on one line.
