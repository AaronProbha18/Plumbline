## MODIFIED Requirements

### Requirement: Reproducible report

The eval runner SHALL write a report recording the LLM, embedding and
judge model identifiers, the golden set version, each metric per
connector, and the per-question results. For each answerable question,
the per-question results SHALL include the rank and similarity score of
the best supporting chunk among those retrieved, or record that it was
not retrieved. Each per-question result SHALL record whether the
corrective retry ran (`retried`; null when no model call was made), and
each connector's metrics SHALL include `retry_rate` (retried among the
questions the model was called for) and `retry_rescue_rate` (retried and
then answered, among retried; null when nothing was retried).

#### Scenario: Report written

- **WHEN** an eval run finishes
- **THEN** a report file exists containing the model identifiers and every metric per connector

#### Scenario: Supporting chunk located

- **GIVEN** an answerable question whose supporting chunk was retrieved at position 2 with score 0.61
- **WHEN** it is scored
- **THEN** its result records `support_rank` 2 and `support_score` 0.61

#### Scenario: Supporting chunk not retrieved

- **GIVEN** an answerable question whose supporting chunk was not among those retrieved
- **WHEN** it is scored
- **THEN** its result records `support_rank` and `support_score` as null

#### Scenario: Retry recorded

- **GIVEN** four questions: one retried and answered, one answered first time, one retried and still abstained, one refused at the retrieval threshold
- **WHEN** the run is aggregated
- **THEN** `retry_rate` is 2/3 and `retry_rescue_rate` is 1/2; the refused question's `retried` is null

#### Scenario: Nothing retried

- **GIVEN** no question needed the retry
- **WHEN** the run is aggregated
- **THEN** `retry_rate` is 0 and `retry_rescue_rate` is null
