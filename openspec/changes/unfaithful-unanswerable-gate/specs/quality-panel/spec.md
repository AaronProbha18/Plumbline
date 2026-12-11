## ADDED Requirements

### Requirement: Rule failure on the Connectors card

The Connectors card SHALL explain a failure caused by the unfaithful-unanswerable rule.

#### Scenario: Only the rule failed

- **GIVEN** a quality summary where docx passes every metric and has `failed_rule` "unanswered-unfaithful"
- **WHEN** the Connectors page opens
- **THEN** the docx card shows a failing status, not "Below bar", and the line "Failed: an unanswerable question got an unfaithful answer (see the eval summary)"

#### Scenario: Unknown rule code

- **GIVEN** a quality summary where docx failed with a `failed_rule` code the app does not know, and every metric passes
- **WHEN** the Connectors page opens
- **THEN** the docx card shows a failing status and the line "Failed: see the eval summary"

#### Scenario: Summary without the rule field

- **GIVEN** a summary written before `failed_rule` existed
- **WHEN** the Connectors page opens
- **THEN** the cards show as before, with no error
