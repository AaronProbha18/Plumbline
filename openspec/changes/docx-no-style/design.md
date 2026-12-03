## Context

`DocxConnector.parse` wraps only `docx.Document(...)`, `iter_inner_content()` and the core title in `try`; it then reads `b.style.name` / `block.style.name` at `docx.py` lines 46, 60 and 69. In python-docx 1.2.0, `Paragraph.style` is `None` when the paragraph has no `w:pStyle` and the document has no default paragraph style, and `BaseStyle.name` (`docx/styles/style.py:89-93`) is `None` when the style has no `w:name`. Either gives an `AttributeError` and HTTP 500. Reproduced in triage with a synthetic file whose `w:default="1"` was stripped from `styles.xml`.

## Decisions

### Helper at the three sites (triage decision 1)

```python
def _style_name(block) -> str:
    style = block.style
    return (style.name if style is not None else None) or ""
```

- Used at lines 46, 60, 69. `_heading_level("")` returns None and `"" != "List Bullet"`, so such a paragraph is body text.
- **Rejected**: widening the `try` over the whole `parse`. It would report our own bugs as "unreadable DOCX".
- A grep of `docx.py` finds no other `.style` access; tables read only `cell.text`.

### Tests (triage decision 2)

- Both files built in the test from `docx.Document()` with one heading and one body paragraph of synthetic text, saved to bytes, then edited in the zip:
  - **no default style**: remove `w:default="1"` from `word/styles.xml`; the body paragraph has no `w:pStyle`.
  - **unnamed style**: remove the `w:name` element of the style the body paragraph uses.
- Each asserts `parse` returns a document whose sections contain the body text. Both fail on today's code with `AttributeError`.
- Existing `test_docx_connector.py` tests and the conformance kit pass unchanged.

### No-change check on the golden corpus (triage decision 4)

- Before the fix, parse each `evals/connectors/docx/corpus/*.docx` (4 files) and capture `(title, [(locator, text)])`; after the fix, parse again and assert equality. Run as a one-off script; the output (file names, section counts, "identical") goes in `verification.md`. Replaces a full eval run.

## Interfaces

```python
def _style_name(block) -> str: ...
```

## Data

none

## Risks / Open Questions

- none
