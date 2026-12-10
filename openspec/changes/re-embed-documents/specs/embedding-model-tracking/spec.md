## ADDED Requirements

### Requirement: Retrieval reads only the configured model's vectors

Retrieval SHALL rank only chunks of documents whose recorded embedding model is the configured one. The embeddings status SHALL report how many documents are left out and the active re-embed job, and the mismatch notice SHALL say so ("2 documents are still being re-embedded" during a run).

#### Scenario: Mixed corpus

- **GIVEN** some documents on model A and some on the configured model B
- **WHEN** a question is asked
- **THEN** only B documents' chunks are ranked, and the status reports the number of A documents

### Requirement: Filtered abstentions are not unanswered

When answering abstains and documents in scope were left out by the model filter, the reply SHALL say "N documents use another embedding model and weren't searched", and the question SHALL NOT be logged as unanswered.

#### Scenario: Abstains because documents were left out

- **GIVEN** documents in scope that use another embedding model, and no usable chunk on the configured one
- **WHEN** a question is asked
- **THEN** the reply names how many documents weren't searched, and no unanswered entry is created
