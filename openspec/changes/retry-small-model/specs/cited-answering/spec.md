## ADDED Requirements

### Requirement: Corrective retry kept only on evidence

The corrective retry SHALL be kept only if a measurement with the small chat model `qwen2.5:1.5b` (docx and pdf, two runs each) shows, across all four runs: at least 5 retried questions, more rescued than harmed, and rescued at least 10% of retried. A retried question is rescued when it is answerable and answered correctly, neutral when it ends abstained, and harmed when it is answered but incorrect or unanswerable. Otherwise the retry SHALL be removed, and a reply without a valid citation SHALL abstain after one model call. The counts and the decision SHALL be recorded in `verification.md`.

#### Scenario: Summaries recorded

- **GIVEN** `PLUMBLINE_LLM=ollama:qwen2.5:1.5b` and the other eval settings as in the #26 runs
- **WHEN** `plumbline-eval --connectors pdf,docx` runs twice
- **THEN** both summaries are committed with `retry_rate` and `retry_rescue_rate` per connector, and `verification.md` has rescued, neutral and harmed per run

#### Scenario: Too few retries

- **GIVEN** fewer than 5 retried questions across the four runs
- **WHEN** the rule is applied
- **THEN** the retry is removed

#### Scenario: Retry kept

- **GIVEN** at least 5 retried, rescued greater than harmed, and rescued at least 10% of retried
- **WHEN** the rule is applied
- **THEN** the retry is kept and the backend guide records the numbers and the reason

#### Scenario: Retry removed

- **GIVEN** the rule says remove
- **WHEN** a reply has answer text but no valid citation, or citation markers only
- **THEN** the system abstains after exactly one model call, never showing a citation-only answer, and the baseline model's docx and pdf evals show no regression beyond run-to-run noise in two runs
