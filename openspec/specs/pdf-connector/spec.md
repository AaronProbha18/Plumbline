# pdf-connector Specification

## Purpose

What the built-in PDF connector extracts and guarantees. Introduced by the `pdf-table-rows` change.

## Requirements

### Requirement: PDF table rows stay together

The built-in PDF connector SHALL keep each table row's cells together on one line in a page's section text, in reading order.

#### Scenario: Table rows on one line

- **GIVEN** the PDF corpus pages that hold a table
- **WHEN** the connector parses them
- **THEN** each table row's cells appear together on one line in the section text (the five rows defined in `design.md`), and a unit test covers it

### Requirement: PDF sections and errors unchanged

The PDF connector SHALL produce one section per page with text, located as `p. N`, take the title from the PDF metadata or else the filename stem, remove control characters, raise `ParseError` for unreadable or text-less files, and pass the connector conformance kit.

#### Scenario: Pages and key facts

- **GIVEN** any PDF in the corpus
- **WHEN** parsed
- **THEN** sections are still one per page with locator `p. N`, and every golden key fact is still on its supporting page (30/30)

#### Scenario: Corrupt files

- **GIVEN** the corrupt PDFs in `evals/connectors/pdf/corpus/corrupt/`
- **WHEN** parsed
- **THEN** each raises `ParseError`, as today

#### Scenario: Conformance

- **GIVEN** the connector conformance kit
- **WHEN** it runs against the PDF connector
- **THEN** it passes

### Requirement: PDF table question q21 is answered

The change SHALL make the PDF eval answer q21 with a citation in the post-change run, or its source row SHALL appear on one line in the extracted text, in which case the remaining failure is recorded as the negation question. In both cases no other PDF question SHALL regress, and faithfulness, abstention and hit-rate SHALL stay within the run-to-run noise.

#### Scenario: PDF eval

- **GIVEN** the full PDF eval on the M1 with judge `qwen2.5:7b`, threshold 0.3, top-k 5, run once (a second time if the eval plan's trigger rule applies)
- **WHEN** the run or runs finish
- **THEN** q21 is answered with a citation, or its source row is on one line in the extracted text and the remaining failure is recorded as the negation question; no question that passed in the baseline runs fails; faithfulness, abstention and hit-rate are within the baseline spread; and `verification.md` compares the failing-question lists question by question

#### Scenario: PDF text has no pdfplumber artefacts

- **GIVEN** every PDF in the corpus
- **WHEN** the connector parses it
- **THEN** no section contains a `(cid:` token or a control character

#### Scenario: q21 still fails with the row fixed

- **GIVEN** q21 still abstains in a post-change run
- **WHEN** the extracted text of `trail-ebike-manual` p. 1 shows `Frame sizes` and `S, M, L` on one line
- **THEN** the result is recorded as "parsing fix correct, remaining failure is the negation question", and is not a failed change

#### Scenario: DOCX not run

- **GIVEN** the change touches only the PDF connector and no shared code
- **WHEN** the change is verified
- **THEN** no DOCX eval is required; if shared code (chunking, for example) is touched, the DOCX eval is added
