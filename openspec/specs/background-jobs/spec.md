# background-jobs Specification

## Purpose

Running long work off the request path: a job is submitted, runs on a worker thread in the API process, and is polled by public id. One active job per kind is a database rule, a failed job reveals no internals, interrupted jobs are failed at startup, and features reach the runner only through the `JobRunner` protocol. Introduced by the `job-runner` change (issue #101); Re-check all is the first kind.

## Requirements

### Requirement: Submit and poll a job

The system SHALL run long work as a background job in the API process. Submitting SHALL return a public job id at once. `GET /jobs/{job_id}` SHALL return the job's kind, state (`queued`, `running`, `succeeded` or `failed`), progress (`done` of `total`), result, error and timestamps, with public ids only.

#### Scenario: Progress until done

- **GIVEN** a submitted job
- **WHEN** its status is polled while it runs
- **THEN** the state is `running` with progress increasing, and finally `succeeded` with its result

#### Scenario: Unknown job

- **GIVEN** a job id that does not exist
- **WHEN** its status is requested
- **THEN** the response is 404 `{"detail": "Job not found"}` with no internal details

### Requirement: One active job per kind

The system SHALL allow at most one `queued` or `running` job of each kind, enforced by the database. Submitting a kind that already has an active job SHALL return that job's id instead of creating another.

#### Scenario: Concurrent submits

- **GIVEN** no active job of a kind
- **WHEN** two submits of that kind arrive at the same time
- **THEN** one job is created and both submits return its id

### Requirement: Failed jobs reveal no internals

A failed job's `error` SHALL be a fixed message, and neither `error` nor `result` SHALL contain a filesystem path or traceback. The original exception SHALL be logged.

#### Scenario: Handler raises

- **GIVEN** a job whose work raises an exception mentioning a filesystem path
- **WHEN** its status is requested
- **THEN** the state is `failed`, `error` is `job failed`, no path appears in the body, and the exception is in the log

### Requirement: Restart recovery

Background jobs SHALL assume a single API process. At startup, every `queued` or `running` job SHALL be marked `failed` with the error `interrupted by restart`, and can be resubmitted.

#### Scenario: App restarts during a job

- **GIVEN** a job that was running when the app stopped
- **WHEN** the app starts again
- **THEN** the job's state is `failed` with `interrupted by restart`, not `running`

### Requirement: The app stays usable while a job runs

Jobs SHALL run off the request path, so other requests are served while a job runs.

#### Scenario: Chat and pages during a job

- **GIVEN** a job that is running
- **WHEN** other endpoints are called
- **THEN** they respond as usual

### Requirement: Features use the job protocol

Features SHALL submit and read jobs only through the `JobRunner` protocol in `core`, and SHALL NOT import `infra`.

#### Scenario: Boundary test

- **GIVEN** the feature packages
- **WHEN** `test_boundaries.py` runs
- **THEN** no file under `features/` imports `plumbline.infra`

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
