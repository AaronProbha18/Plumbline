## MODIFIED Requirements

### Requirement: Index samples on request

The system SHALL provide `POST /documents/samples`, which indexes every file in the samples directory through the normal ingestion path and returns the indexed and failed files. No failure reason or error body SHALL contain a filesystem path or traceback.

#### Scenario: All samples indexed

- **GIVEN** no indexed documents
- **WHEN** the sample-index endpoint is called
- **THEN** every sample is indexed and listed by `GET /documents`

#### Scenario: Idempotent

- **GIVEN** samples already indexed
- **WHEN** the endpoint is called again
- **THEN** no document or passage is duplicated, and each sample is reported with `created: false`

#### Scenario: One sample fails to parse

- **GIVEN** a samples directory with one file that fails to parse
- **WHEN** the endpoint runs
- **THEN** the response's `failed` list names that file with the connector's fixed reason, or `file could not be parsed` if that reason contains a path or traceback; the original error is logged, and the other samples are still indexed

#### Scenario: Samples directory missing

- **GIVEN** `PLUMBLINE_SAMPLES_DIR` points to a missing directory
- **WHEN** the endpoint is called
- **THEN** it returns 404 with the body `{"detail": "samples directory not found"}`, and the path is logged, not returned
