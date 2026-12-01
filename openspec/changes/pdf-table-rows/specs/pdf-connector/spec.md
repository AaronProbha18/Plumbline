## ADDED Requirements

### Requirement: PDF table rows stay together

The built-in PDF connector SHALL keep each table row's cells together on one line in a page's section text, in reading order.

#### Scenario: Table rows on one line

- **GIVEN** the PDF corpus pages that hold a table
- **WHEN** the connector parses them
- **THEN** each table row's cells appear together on one line in the section text (4/4 spike rows), and a unit test covers it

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

### Requirement: PDF correctness rises

The change SHALL raise PDF correctness against the baseline by more than the measured run-to-run variation without regressing faithfulness, abstention or hit-rate, and SHALL leave DOCX results unchanged.

#### Scenario: PDF eval

- **GIVEN** the full PDF eval with the baseline models and threshold 0.3
- **WHEN** it runs
- **THEN** correctness is higher than the baseline by more than the measured run-to-run variation, faithfulness, abstention and hit-rate do not regress, and `verification.md` lists which previously failing questions now pass

#### Scenario: DOCX unchanged

- **GIVEN** the DOCX eval
- **WHEN** it runs
- **THEN** its results are unchanged, as this change does not touch the DOCX connector
