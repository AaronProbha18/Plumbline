## 1. Dependency

- [x] 1.1 Check the licenses of pdfplumber and every package it adds (pdfminer.six, pypdfium2, others in the lock diff); record them in `verification.md`. Stop on GPL, AGPL, non-open-source or unclear licences (LGPL as a normal library is allowed).

## 2. Baseline

- [x] 2.1 Rebase on `main`. Take the baseline from #26's two committed PDF runs (`agf-run1`, `agf-run2`; M1, `qwen2.5:7b`) instead of a new run, and record in `verification.md` their metrics, the failing question (pdf q21) and the premise check (q21 is a table question). No code changes.

## 3. Connector

- [x] 3.1 Unit test (failing first): on the corpus table pages, each of the 4 spike rows' cells appear on one line.
- [x] 3.2 Switch `pdf.py` to pdfplumber, keeping sections, locator, title rule, control-character strip and `ParseError`; add `pdfplumber`, remove `pypdf` if no other import remains. Tests: 3.1 passes, 30/30 golden key facts on their supporting pages, every corrupt file raises `ParseError`, conformance kit passes.

- [x] 3.3 Strip pdfplumber's literal `(cid:N)` tokens (bullets) from page text the same way control characters are stripped (removed, not replaced), so the text matches what pypdf produced. Corpus-wide test (failing first, output kept in `verification.md`): no `(cid:` and no control characters in any section of any corpus PDF. Record a before/after text diff of the corpus that shows only the 9 `(cid:127)` removals, the golden key-fact check (30/30) and a clean full backend suite.

## 4. Eval and docs

- [x] 4.1 Evidence: one PDF run on the M1 with `qwen2.5:7b` (done; the second-run trigger does not apply because q21's failure is the predicted, explained outcome). Commit its summary as `evals/baselines/pdf-table-rows/run1.summary.json`; record in `verification.md` the settings, metrics, the absence of pass/fail flips against #26, and q21 under the eval-plan outcome rule. The final code (after 3.3) is not evaluated end to end; 3.3's text diff bounds the risk. No DOCX run unless shared code was touched.
- [x] 4.2 `docs/guides/connector-development-guide.md`: name pdfplumber as the PDF parser and note that table rows are kept on one line.
