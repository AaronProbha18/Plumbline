## MODIFIED Requirements

### Requirement: Upload and index a document

The system SHALL accept a PDF or DOCX upload, parse it with the matching
connector, split it into chunks that keep their source locator, embed the
chunks, and store the document and its chunks atomically.

#### Scenario: PDF is indexed

- **WHEN** a valid PDF is uploaded
- **THEN** the response is 201 with a public `document_id`, title, connector `pdf`, chunk count > 0, and `created: true`
- **AND** every stored chunk has a locator naming its page

#### Scenario: DOCX is indexed

- **WHEN** a valid DOCX is uploaded
- **THEN** the response is 201 with connector `docx` and chunk count > 0

#### Scenario: DOCX without a default or named paragraph style

- **GIVEN** a DOCX whose styles define no default paragraph style, or whose paragraph style has no name
- **WHEN** it is uploaded
- **THEN** it is indexed (not a 500), and those paragraphs are treated as body text
