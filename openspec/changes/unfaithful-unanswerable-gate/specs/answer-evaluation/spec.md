## ADDED Requirements

### Requirement: Unfaithful answers to unanswerable questions fail the eval

The eval SHALL fail a connector when a question marked unanswerable in its golden set is answered and the faithfulness judge marks the answer unfaithful, unless the question is on the known-failures list, whatever the averages are.

#### Scenario: Unfaithful answer to an unanswerable question

- **GIVEN** an eval run where an unanswerable question is answered and the faithfulness judge marks the answer unfaithful
- **WHEN** the run is scored
- **THEN** the run fails, and the output names the question

#### Scenario: Refused unanswerable question

- **GIVEN** an unanswerable question that is refused
- **WHEN** the run is scored
- **THEN** it does not fail the run

#### Scenario: Summary lists offenders

- **GIVEN** a run with one or more such questions
- **WHEN** the summary is written
- **THEN** it lists the offending question ids

### Requirement: Known-failures list

The eval SHALL read a committed known-failures list of `{connector, id, issue, reason}` entries, and SHALL report listed offenders without failing the run.

#### Scenario: Listed offender

- **GIVEN** docx q31 is on the list with issue 143, and q31 is answered unfaithfully
- **WHEN** the run is scored
- **THEN** q31 is reported as listed, and it does not fail the run

#### Scenario: Entry without an issue

- **GIVEN** a list entry with no issue number
- **WHEN** the eval starts
- **THEN** it stops before running any connector and names the entry

#### Scenario: Stale entry

- **GIVEN** a listed question that was evaluated in this run and was refused or answered faithfully
- **WHEN** the run is scored
- **THEN** it is reported as "stale, remove from known failures", and it does not fail the run

#### Scenario: Listed question not evaluated

- **GIVEN** a listed question that this run did not evaluate (a sample that skipped it, or its connector not run)
- **WHEN** the run is scored
- **THEN** it is not reported as stale
