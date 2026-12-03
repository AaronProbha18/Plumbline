## 1. Fix

- [x] 1.1 Before changing code, capture title, sections and locators of every `evals/connectors/docx/corpus/*.docx` (one-off script). Add the two in-memory tests from `design.md` (no default style; unnamed style) and show they fail with `AttributeError`.
- [x] 1.2 `_style_name` helper at lines 46, 60, 69. Both new tests, the existing DOCX tests and the conformance kit pass. Re-parse the golden corpus and assert it is identical to the capture; record the output in `verification.md`.
