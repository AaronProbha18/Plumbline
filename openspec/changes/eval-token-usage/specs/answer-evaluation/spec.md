## ADDED Requirements

### Requirement: Token usage and cost per connector

The eval runner SHALL record, for every scored question, the prompt and completion tokens of the chat model (summed over all its calls for that question, the retry included) and, separately, of the judge, from the usage each model call returns. The full report SHALL hold these per question. The summary SHALL hold, per connector and separately for the chat model and the judge, the mean and p95 of prompt and of completion tokens per question, the cost per 100 questions, and the number of questions whose calls reported no usage. The cost SHALL come from the bundled price map; a model the map does not price SHALL read `"not priced"`, never 0, and the summary SHALL record the LiteLLM version whose price map was used. A question whose calls reported no usage SHALL record null tokens, never 0, and SHALL be left out of the mean, p95 and cost. The summary SHALL hold counts and costs only: no prompts, answer text, or keys.

#### Scenario: Tokens per connector

- **GIVEN** a full eval run
- **WHEN** the summary is written
- **THEN** each connector has prompt and completion tokens per question (mean, p95) for the chat model, and separately for the judge

#### Scenario: Retry counted in the answer

- **GIVEN** a question whose answer made two chat calls of 100 and 120 prompt tokens
- **WHEN** it is scored
- **THEN** its chat prompt tokens are 220

#### Scenario: Priced model

- **GIVEN** a model the price map prices
- **WHEN** the run finishes
- **THEN** its `cost_per_100` is a number in US dollars, and the summary's `price_map` names the LiteLLM version used

#### Scenario: Local model not priced

- **GIVEN** a model the price map does not price, or prices at 0
- **WHEN** the run finishes
- **THEN** its `cost_per_100` is `"not priced"`, never 0

#### Scenario: Usage not reported

- **GIVEN** a question whose chat call returned no usage
- **WHEN** it is scored
- **THEN** its chat tokens are null, the connector's chat `unreported` count is 1, and the mean leaves it out

#### Scenario: Counts only in the summary

- **GIVEN** the shareable summary
- **WHEN** read
- **THEN** it holds counts and costs only: no prompts, answers or keys

#### Scenario: Older summary still loads

- **GIVEN** a summary written before this change
- **WHEN** the Quality view and `GET /quality` read it
- **THEN** they work as today, and adding a `tokens` block to that summary leaves the `GET /quality` response unchanged
