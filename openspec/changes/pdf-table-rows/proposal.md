Issue: #80

## Why

pypdf flattens tables: a row's cells no longer sit together on one line. On the committed #26 runs (M1, `qwen2.5:7b`) PDF correctness is 0.967 and the one failing question, pdf q21 ("Does the Trail E-Bike come in an XL frame size?"), abstains although its source, the `Frame sizes | S, M, L` row of a specifications table, was retrieved. The parser fix is plausibly the cause; the question is also a negation, so that is not proven. The golden set has no other question that depends on a table row, so the measurable effect is this one question (0.033).

## What Changes

- The PDF connector extracts page text with pdfplumber instead of pypdf, keeping each table row's cells together on one line in reading order.
- Unchanged: one section per page, locator `p. N`, the title rule (PDF metadata `/Title`, else the filename stem), control characters removed, and `ParseError` for unreadable or text-less files.
- `pypdf` is removed from `backend/pyproject.toml` if nothing else imports it; `pdfplumber` is added after a license check.
- The baseline is #26's two committed PDF runs (`answer-generation-format/agf-run1`, `agf-run2`); no new pre-run. The change is judged by one post-change PDF run on the same machine and judge, and a second only if the eval plan's trigger rule applies.
- Docs: the connector guide names the PDF parser.

## Non-Goals

- OCR, header/footer removal, DOCX changes, answer generation (#26), chunking, golden sets (table questions for the PDF golden set are a separate issue), an XLSX connector.

## Capabilities

### New

- `pdf-connector`: what the built-in PDF connector extracts and guarantees.

### Modified

- none

## Risk

| Area | Yes/No | Note |
| --- | --- | --- |
| Answer quality (retrieval, ranking, chunking, embeddings, prompts, graph) | Yes | Section text for every PDF changes, so chunks, embeddings and answers change. Judged by the eval. |
| Connector / ingestion | Yes | The PDF connector's parser changes; the contract and conformance kit do not. |
| Auth / document ACLs | No | |
| Public API or stream contract | No | |
| Persistence / migration | No | Existing PDFs keep their old chunks until re-uploaded; the eval indexes from scratch. |
| New external dependency or service | Yes | `pdfplumber` (and its dependencies); license reviewed in task 1.1. |

## Impact

`backend/src/plumbline/connectors/builtin/pdf.py`, `backend/pyproject.toml`, `backend/uv.lock`, `backend/tests/test_pdf_connector.py`; `evals/baselines/pdf-table-rows/` (post-run summary); `docs/guides/connector-development-guide.md`.
