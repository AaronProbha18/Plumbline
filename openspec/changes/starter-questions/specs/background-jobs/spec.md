## ADDED Requirements

### Requirement: Job kinds

The system SHALL know exactly these job kinds: `recheck_all` (re-check the open Unanswered questions) and `starter_questions` (write starter questions for unprocessed documents). The database CHECK and the API's `kind` set SHALL list the same kinds.

#### Scenario: Starter-questions kind

- **GIVEN** a `starter_questions` job is submitted
- **WHEN** `GET /jobs/{job_id}` is called
- **THEN** its `kind` is `starter_questions`

#### Scenario: Kinds in step

- **GIVEN** the `jobs_kind_check` constraint and the `JobKind` set
- **WHEN** the test suite runs
- **THEN** they list the same kinds
