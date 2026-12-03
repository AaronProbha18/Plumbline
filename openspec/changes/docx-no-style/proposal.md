Issue: #126

## Why

Uploading a DOCX whose `styles.xml` marks no paragraph style as default returns HTTP 500 instead of indexing it. Confirmed in triage with python-docx 1.2.0 on a synthetic file: `paragraph.style` is `None`, and `DocxConnector.parse` reads `.style.name` outside its `try`, raising `AttributeError`. Triage also found a second crash at the same sites: `Style.name` is `None` for a style with no `w:name`, and `_heading_level(None)` fails.

## What Changes

- `connectors/builtin/docx.py`: a `_style_name(block) -> str` helper returns the style's name, or `""` when the block has no style or the style has no name. It replaces `.style.name` at all three accesses (lines 46, 60, 69; a grep finds no others, and tables read only `cell.text`). Such paragraphs are body text.
- No wider `try`: our own bugs must not turn into "unreadable DOCX".
- Tests build both failing files in memory from a fresh `docx.Document()`; no binary fixture is committed.
- A no-model check proves files that parse today are unchanged: every golden DOCX is parsed before and after, and its sections and locators compared.

## Non-Goals

- New style handling (custom heading styles stay a known gap); other connectors.

## Capabilities

### New

- none

### Modified

- `document-ingestion`: "Upload and index a document" gains a scenario for a DOCX with no default paragraph style or an unnamed style.

## Risk

| Area | Yes/No | Note |
| --- | --- | --- |
| Answer quality (retrieval, ranking, chunking, embeddings, prompts, graph) | No | For any DOCX that parses today the helper returns the same names; checked on the golden corpus. |
| Connector / ingestion | Yes | DOCX files that crashed with 500 now parse. |
| Auth / document ACLs | No | |
| Public API or stream contract | No | |
| Persistence / migration | No | |
| New external dependency or service | No | |

## Impact

`backend/src/plumbline/connectors/builtin/docx.py`, `backend/tests/test_docx_connector.py`.
