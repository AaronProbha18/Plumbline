## ADDED Requirements

### Requirement: Usage recorded per model call

For every answer, the app SHALL record one entry per model call with `model`, `prompt_tokens`, `completion_tokens`, `ms`, `sources` (the number of chunks sent) and `reason`, and no cost field. Tokens the provider did not report SHALL be null, never 0. Recording SHALL NOT change the requests sent to the model.

#### Scenario: Requests unchanged

- **GIVEN** the same question and chunks as a fixture captured from `main` after #112
- **WHEN** the graph answers it with usage recording on, for an answered, a retried-then-answered, a retried-then-abstained and a not-in-sources case
- **THEN** the prompts, message lists, parameters, number of calls and retry decisions are byte-identical to the fixture

#### Scenario: Retry recorded as two calls

- **GIVEN** an answer that needed the corrective retry
- **WHEN** it finishes
- **THEN** its usage has two entries, the first with reason `retry_no_citation` or `retry_no_text`, the second `answered` or `abstained`

#### Scenario: Tokens not reported

- **GIVEN** a model call that returns no token counts
- **WHEN** it is recorded
- **THEN** its token fields are null, and `ms` and `model` are still set

### Requirement: Usage streamed and saved

The `done` stream event SHALL carry `usage`, the list of calls, empty when no model was called, with no question, answer or document text. The answer row SHALL store the same list; a reopened conversation SHALL return it per turn. An answer saved before this change SHALL return `usage` null.

#### Scenario: Done carries usage

- **GIVEN** a chat answer
- **WHEN** the stream completes
- **THEN** `done` has `usage` with one entry per call and only the fields above

#### Scenario: Refused before generation

- **GIVEN** a question whose retrieval scored below the threshold
- **WHEN** the refusal is sent
- **THEN** `done` has `usage` `[]`

#### Scenario: Reopened conversation

- **GIVEN** a saved answer that took two calls
- **WHEN** its conversation is reopened
- **THEN** its turn has the same two entries as when it was answered

#### Scenario: Older answers

- **GIVEN** an answer saved before this change
- **WHEN** its conversation is reopened
- **THEN** its turn has `usage` null

### Requirement: Usage chip under each answer

Each answer SHALL show a muted chip under its citations with the total tokens and seconds across its calls, plus the call count when more than one. Activating it SHALL expand an inline panel below it showing the model and "local, no cost", prompt tokens and sources, answer tokens, time, and one row per call (model, tokens, time, reason) when there is more than one. Token fields that are null SHALL be hidden. A refusal before any model call SHALL show "no model call", not expandable. An answer with usage null SHALL show no chip. The panel SHALL start collapsed; the browser SHALL remember the last open or closed choice, falling back to collapsed when storage is unavailable. The chip SHALL be a button with `aria-expanded`, operable with Enter and Space, and the panel SHALL be announced.

#### Scenario: Local answer

- **GIVEN** an answer from a local model
- **WHEN** it finishes streaming
- **THEN** a collapsed chip shows total tokens and seconds, and the expanded panel shows "local, no cost", never "$0"

#### Scenario: Two calls

- **GIVEN** an answer that took two model calls
- **WHEN** it finishes
- **THEN** the chip shows the summed tokens and time with "2 calls", and the panel lists each call with its model, tokens, time and reason

#### Scenario: Same usage after reopening

- **GIVEN** a saved conversation
- **WHEN** it is reopened
- **THEN** each answer shows the same chip and per-call rows as when first answered

#### Scenario: Tokens hidden when not reported

- **GIVEN** an answer whose calls reported no tokens
- **WHEN** the chip is shown
- **THEN** token fields are hidden, never 0, and time and model are shown

#### Scenario: No model call

- **GIVEN** a refusal because retrieval scored below the threshold
- **WHEN** the refusal appears
- **THEN** the chip reads "no model call" and cannot be expanded

#### Scenario: Older answers

- **GIVEN** answers saved before this change
- **WHEN** they are shown
- **THEN** they have no chip, with no error and no zeros

#### Scenario: Keyboard and screen reader

- **GIVEN** a keyboard or screen-reader user
- **WHEN** they reach the chip
- **THEN** it is a button with `aria-expanded`, Enter and Space toggle it, and the panel is announced

#### Scenario: Remembered choice

- **GIVEN** the user expanded the panel last time
- **WHEN** they open a new answer in the same browser
- **THEN** it starts expanded; with storage unavailable it starts collapsed
