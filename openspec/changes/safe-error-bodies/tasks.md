## 1. Safety net and sources

- [x] 1.1 `core/errors.py`: `INTERNALS`, `PARSE_FALLBACK`, `safe_parse_message`. Unit tests: Windows path, POSIX path, traceback marker, `site-packages` give the fallback; every current fixed message (listed in `design.md`) passes unchanged.
- [x] 1.2 `pdf.py` and `docx.py` raise fixed `ParseError("unreadable PDF")` / `("unreadable DOCX")` `from exc`. `test_pdf_connector.py`, the DOCX tests and the conformance kit still pass.

## 2. Responses and logging

- [x] 2.1 `api/errors.py`: a `ParseError` handler that logs at warning with `exc_info` and returns `safe_parse_message`. `test_error_map.py::test_parse_error_422` expects `{"detail": "unreadable PDF"}` and `caplog` shows the cause; `_no_internals` uses `INTERNALS`; add the corrupt DOCX 422 check and the fake-connector `C:\Users\x\a.pdf` case (fallback body, original logged).
- [x] 2.2 `features/documents/service.py`: samples 404 `"samples directory not found"` with the path logged; `failed[].reason` via `safe_parse_message`, each failure logged. Update `test_samples_dir_missing_404` and the service test (line 125) to the fixed text plus `caplog`; `_no_internals` on every `failed[].reason`; the fake-connector path case through the samples loop.

## 3. Docs

- [x] 3.1 `docs/guides/connector-development-guide.md`: the `ParseError` message rule, the fixed example (`raise ParseError("not UTF-8 text") from exc`), the safety net and its limits, third-party responsibility. Grep docs for "samples directory not found" or "naming the path" and update.
