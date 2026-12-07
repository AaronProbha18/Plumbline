## ADDED Requirements

### Requirement: The sweep is submitted once at startup

When the API starts, after failing the jobs the previous run left active, the system SHALL submit the `starter_questions` job once if any document is unprocessed, and SHALL submit nothing otherwise. The check SHALL run only if that recovery succeeded, and SHALL wait at most as long as recovery for a database connection. Startup SHALL NOT wait for the job, and a failure of the check or the submit SHALL be logged and SHALL NOT stop the app.

#### Scenario: Unprocessed documents at startup

- **GIVEN** unprocessed documents exist
- **WHEN** the app starts
- **THEN** a `starter_questions` job is queued and processes them

#### Scenario: Nothing to process

- **GIVEN** every document is already processed
- **WHEN** the app starts
- **THEN** no new job row is created

#### Scenario: Sweep interrupted by a restart

- **GIVEN** a `running` `starter_questions` job row and unprocessed documents when the app starts
- **WHEN** startup finishes
- **THEN** that row is `failed` and a new sweep is queued

#### Scenario: Recovery failed

- **GIVEN** recovery of interrupted jobs fails at startup
- **WHEN** the app starts
- **THEN** the check is not attempted and the app starts

#### Scenario: Slow connection

- **GIVEN** getting a connection for the check times out
- **WHEN** the app starts
- **THEN** startup finishes within the recovery wait plus a small margin, and the failure is logged

#### Scenario: Submit fails

- **GIVEN** the submit at startup raises
- **WHEN** the app starts
- **THEN** the app still starts, and the failure is logged with its stack trace
