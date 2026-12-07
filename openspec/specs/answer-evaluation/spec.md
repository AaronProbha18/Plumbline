# answer-evaluation Specification

## Purpose

Golden sets, scoring, and the per-connector 80% gate. Introduced by the `rag-foundation` change.

## Requirements

### Requirement: Golden set per connector

Every supported connector SHALL have a fixture corpus and a golden set of
questions with reference answers and supporting passages, of which at
least 20% are unanswerable from the corpus. All content SHALL be
synthetic or permissively licensed public material with its source
recorded.

#### Scenario: Golden set shape is validated

- **WHEN** the eval runner loads a connector's golden set
- **THEN** it fails fast if any question lacks a reference answer or the unanswerable share is below 20%

### Requirement: Per-connector trust gate

The eval runner SHALL, for each connector, ingest its fixture corpus into
an isolated store, ask every golden question through the production
answer graph, and score answer correctness, faithfulness, abstention on
unanswerable questions, and retrieval hit-rate@k. It SHALL exit non-zero
if correctness, faithfulness, or abstention is below 0.80 for any
connector.

#### Scenario: Connector meets the bar

- **GIVEN** a connector scores correctness 0.86, faithfulness 0.91, abstention 0.83
- **WHEN** the eval runner completes
- **THEN** the connector is reported PASS and the exit code is 0

#### Scenario: Connector misses the bar

- **GIVEN** a connector scores faithfulness 0.74
- **WHEN** the eval runner completes
- **THEN** that connector is reported FAIL naming the metric, and the exit code is non-zero

### Requirement: Judge validation

The eval runner SHALL check the LLM judge against a set of human-labelled
cases before scoring, and SHALL refuse to report a gate result if judge
agreement with the human labels is below 0.80.

#### Scenario: Unreliable judge

- **GIVEN** the configured judge agrees with 6 of 10 human labels
- **WHEN** the eval runner starts
- **THEN** it stops with an error naming the judge model and its agreement rate, and reports no PASS/FAIL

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
