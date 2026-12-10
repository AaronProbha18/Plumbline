## ADDED Requirements

### Requirement: Re-embed documents in place

The system SHALL provide a `re_embed` job, started by `POST /documents/re-embed`, that re-embeds every document whose recorded embedding model differs from the configured one. Each document SHALL be one transaction that updates its chunks' vectors in place and records the configured model. Chunk ids SHALL be kept. Only one `re_embed` job SHALL be active at a time.

#### Scenario: Model A to model B

- **GIVEN** documents recorded under model A and the app configured with model B of the same dimension
- **WHEN** the re-embed job runs to completion
- **THEN** every document's chunks are re-embedded with B, each document records B, `GET /models/embeddings/status` reports no mismatch, and starter questions are still there

#### Scenario: Interrupted

- **GIVEN** a re-embed job that is interrupted
- **WHEN** the app restarts
- **THEN** no document has a mix of old and new vectors, and running the job again re-embeds only the documents still on A

#### Scenario: Upload during a run

- **GIVEN** a running re-embed job and documents still on model A
- **WHEN** a document is uploaded
- **THEN** it is refused with 409 `embedding_model_mismatch`, and the message says "Re-embedding is in progress (3 of 12). Upload again when it finishes." with the job's real counts

#### Scenario: One at a time

- **GIVEN** a running re-embed job
- **WHEN** another is requested
- **THEN** the running job's id is returned and no second job starts

### Requirement: Refuse a different dimension

Before creating the job, the system SHALL compare the configured model's vector length with the `chunks.embedding` column's dimension. If they differ, it SHALL return 409 with `code: embedding_dimension_mismatch` and a message saying a migration is needed, and SHALL change nothing. If the configured model can't be reached, it SHALL return 503 with `code: embedding_provider_unavailable` and create no job.

#### Scenario: Different dimension

- **GIVEN** a configured model whose vectors are a different length than the column
- **WHEN** the job is requested
- **THEN** it returns 409 with the message, no job row is created, and no vector changes

#### Scenario: Provider down

- **GIVEN** an embedding model that can't be reached
- **WHEN** the job is requested
- **THEN** it returns 503 with `code: embedding_provider_unavailable`, and no job row is created

### Requirement: A dead provider fails the job

After 3 provider errors in a row (a success resets the count), the job SHALL end `failed` with the reason "embedding model unreachable". A one-off failure on a document SHALL be listed in `failed` and the run SHALL go on.

#### Scenario: Provider goes away mid-run

- **GIVEN** a running re-embed job
- **WHEN** the provider fails 3 documents in a row
- **THEN** the job ends `failed` with "embedding model unreachable", and no document has a mix of old and new vectors

### Requirement: Re-embed from the mismatch notice

The mismatch toast and the sidebar marker's details panel SHALL offer "Re-embed documents". While a run is active, they SHALL show progress ("Re-embedding 3 of 12"), and when it ends, a result toast SHALL report how many were re-embedded or failed.

#### Scenario: Start and follow a run

- **GIVEN** an embedding-model mismatch
- **WHEN** the person chooses "Re-embed documents"
- **THEN** progress shows inline, and a result toast follows when the job ends
