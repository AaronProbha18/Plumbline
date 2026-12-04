## 1. Dependency

- [x] 1.1 Check the licenses of pdfplumber and every package it adds (pdfminer.six, pypdfium2, others in the lock diff); record them in `verification.md`. Stop on GPL, AGPL, non-open-source or unclear licences (LGPL as a normal library is allowed).

## 2. Baseline

- [x] 2.1 Rebase on `main`. Take the baseline from #26's two committed PDF runs (`agf-run1`, `agf-run2`; M1, `qwen2.5:7b`) instead of a new run, and record in `verification.md` their metrics, the failing question (pdf q21) and the premise check (q21 is a table question). No code changes.

## 3. Connector

- [x] 3.1 Unit test (failing first): on the corpus table pages, each of the 4 spike rows' cells appear on one line.
- [x] 3.2 Switch `pdf.py` to pdfplumber, keeping sections, locator, title rule, control-character strip and `ParseError`; add `pdfplumber`, remove `pypdf` if no other import remains. Tests: 3.1 passes, 30/30 golden key facts on their supporting pages, every corrupt file raises `ParseError`, conformance kit passes.

## 4. Eval and docs

- [ ] 4.1 Run the PDF eval once on the M1 with `qwen2.5:7b` per `eval-plan.md`; run a second time only if q21 is not answered with a citation, any other PDF question changes between pass and fail compared with #26's runs, or faithfulness or abstention drops by more than 0.034. Commit the summary (summaries) under `evals/baselines/pdf-table-rows/`; record in `verification.md`, question by question against the baseline runs, whether q21 is answered with a citation and that no other question regresses. If q21 still fails, apply the eval-plan outcome rule (check the extracted `Frame sizes` row). No DOCX run unless shared code was touched.
- [x] 4.2 `docs/guides/connector-development-guide.md`: name pdfplumber as the PDF parser and note that table rows are kept on one line.
