## MODIFIED Requirements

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
