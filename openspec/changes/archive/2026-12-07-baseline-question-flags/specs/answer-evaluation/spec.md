## ADDED Requirements

### Requirement: Shareable summary with per-question flags

Next to the full report, the eval runner SHALL write a summary that can be committed as a baseline. Each connector entry SHALL include `per_question`: for every scored question, `id`, `correct`, `faithful` and `abstained`, with no answer text, citations or retrieval data. `abstained` SHALL always be true or false; `correct` SHALL be null for an unanswerable question and false for an answerable question that was abstained; `faithful` SHALL be null when the question was abstained. The summary's `report` SHALL be the full report's file name only, never a path.

#### Scenario: Flags per question

- **GIVEN** an eval run with an answered, an abstained answerable, and an unanswerable question
- **WHEN** the summary is written
- **THEN** `per_question` lists each with exactly the four keys, the abstained one with `faithful` null and `correct` false, the unanswerable one with `correct` null

#### Scenario: No text in the summary

- **GIVEN** an eval run
- **WHEN** the summary is written
- **THEN** it contains no answer text or citations

#### Scenario: Report as a file name

- **GIVEN** an eval run with an absolute `--report` path
- **WHEN** the summary is written
- **THEN** `report` is the report's file name only
