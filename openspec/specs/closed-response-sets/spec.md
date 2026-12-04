# closed-response-sets Specification

## Purpose

Response fields that hold a closed set are typed with exactly that set, so the OpenAPI document lists its values, and each set is kept in step with what closes it (a database CHECK or its producer in code). Introduced by the `literal-closed-sets` change (issue #131).

## Requirements

### Requirement: Closed sets are enums in the API contract

Each response field that holds a closed set SHALL be typed with exactly that set, so the OpenAPI document lists its values: job `kind` and `state`, unanswered `reason`, `feedback_reason` and `dismissal_reason`, quality `result` and connector `result`, model `status`, and health `status`. A set used by both a request and a response SHALL be defined once and used by both. Free-text messages (model status `reason`, documents `failed[].reason`) SHALL stay free text.

#### Scenario: Enum in the OpenAPI document

- **GIVEN** each closed set
- **WHEN** the OpenAPI document is generated
- **THEN** its response field is an `enum` (or `const` for a one-value set) with exactly those values

#### Scenario: Shared request and response set

- **GIVEN** the feedback reason and the dismissal reason
- **WHEN** they are defined
- **THEN** one definition serves both the request and the response

#### Scenario: Bodies unchanged

- **GIVEN** any route
- **WHEN** it is called
- **THEN** the response bytes are unchanged

### Requirement: Closed sets stay in step with what closes them

A set closed by a database CHECK SHALL equal that CHECK's values, read from the database. A set closed in code SHALL contain every value its producer can return. A mismatch SHALL fail the test suite.

#### Scenario: CHECK-backed set

- **GIVEN** job `kind`, job `state`, the feedback reason or the dismissal reason
- **WHEN** the test suite runs
- **THEN** a test asserts the CHECK's values equal the set's values

#### Scenario: Code-closed set

- **GIVEN** unanswered `reason`, quality `result`, model `status` or health `status`
- **WHEN** its producer returns a value outside the set
- **THEN** a test that runs the producer fails
