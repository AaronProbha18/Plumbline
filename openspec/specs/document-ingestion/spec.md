# document-ingestion Specification

## Purpose

Upload, parse via a connector, chunk, embed, store, and idempotency. Introduced by the `rag-foundation` change.

## Requirements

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

### Requirement: Idempotent ingestion

The system SHALL identify documents by the SHA-256 of their bytes and SHALL
NOT create a second copy of an identical file.

#### Scenario: Same file uploaded twice

- **GIVEN** a file was already ingested
- **WHEN** the identical bytes are uploaded again, under any filename
- **THEN** the response is 200 with the original `document_id` and `created: false`, and no new chunks are stored

### Requirement: No partial documents

The system SHALL NOT leave a document stored without its chunks if any
ingestion step fails.

#### Scenario: Embedding fails mid-ingestion

- **GIVEN** the embedding provider errors during ingestion
- **WHEN** a file is uploaded
- **THEN** the request fails with an error response and neither the document nor any of its chunks is stored

### Requirement: Reject unsupported or unreadable files

The system SHALL reject files no registered connector supports, and files
the connector cannot parse, without storing anything. A parse error's body
SHALL be the connector's fixed message, SHALL NOT contain a filesystem path
or traceback, and the original parser error SHALL be logged.

#### Scenario: Unsupported type

- **WHEN** a `.png` file is uploaded
- **THEN** the response is 415 naming the supported types

#### Scenario: Corrupt PDF

- **WHEN** a file with a `.pdf` extension but invalid content is uploaded
- **THEN** the response is 422 with the body `{"detail": "unreadable PDF"}`, nothing is stored, and the parser's own error is logged

#### Scenario: Parse error message containing a path or traceback

- **GIVEN** a connector that raises a parse error whose message contains a filesystem path or traceback
- **WHEN** a file it handles is uploaded
- **THEN** the response is 422 with the body `{"detail": "file could not be parsed"}`, and the original message is logged

### Requirement: List documents

The system SHALL list indexed documents with public id, title, connector,
and creation time, and SHALL NOT expose internal database ids.

#### Scenario: Listing after uploads

- **GIVEN** two documents were ingested
- **WHEN** the document list is requested
- **THEN** both appear with `document_id` values of the form `doc_<ULID>`
