Issue: #80

## Why

PDF correctness (0.700) trails DOCX (0.767) on the same content because pypdf flattens tables: a row's cells no longer sit together, and the model abstains on table questions although the right page was retrieved. About 8 of the 30 answerable questions are answered from a table row.

## What Changes

- The PDF connector extracts page text with pdfplumber instead of pypdf, keeping each table row's cells together on one line in reading order.
- Unchanged: one section per page, locator `p. N`, the title rule (PDF metadata `/Title`, else the filename stem), control characters removed, and `ParseError` for unreadable or text-less files.
- `pypdf` is removed from `backend/pyproject.toml` if nothing else imports it; `pdfplumber` is added after a license check.
- A fresh PDF baseline at the current commit records the failing question ids; the change is judged by the PDF eval against it.
- Docs: the connector guide names the PDF parser.

## Non-Goals

- OCR, header/footer removal, DOCX changes, answer generation (#26), chunking, golden sets, an XLSX connector.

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

`backend/src/plumbline/connectors/builtin/pdf.py`, `backend/pyproject.toml`, `backend/uv.lock`, `backend/tests/test_pdf_connector.py`; `evals/baselines/pdf-table-rows/`; `docs/guides/connector-development-guide.md`.
