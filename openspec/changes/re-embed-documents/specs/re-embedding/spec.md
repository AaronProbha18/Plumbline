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

- **GIVEN** a running re-embed job
- **WHEN** a document is uploaded
- **THEN** it is indexed with B, and the job doesn't re-embed it

#### Scenario: One at a time

- **GIVEN** a running re-embed job
- **WHEN** another is requested
- **THEN** the running job's id is returned and no second job starts

### Requirement: Refuse a different dimension

Before creating the job, the system SHALL compare the configured model's vector length with the `chunks.embedding` column's dimension. If they differ, it SHALL return 409 with a message saying a migration is needed, and SHALL change nothing.

#### Scenario: Different dimension

- **GIVEN** a configured model whose vectors are a different length than the column
- **WHEN** the job is requested
- **THEN** it returns 409 with the message, no job row is created, and no vector changes

### Requirement: Re-embed from the mismatch notice

The mismatch toast and the sidebar marker's details panel SHALL offer "Re-embed documents". While a run is active, they SHALL show progress ("Re-embedding 3 of 12"), and when it ends, a result toast SHALL report how many were re-embedded or failed.

#### Scenario: Start and follow a run

- **GIVEN** an embedding-model mismatch
- **WHEN** the person chooses "Re-embed documents"
- **THEN** progress shows inline, and a result toast follows when the job ends
