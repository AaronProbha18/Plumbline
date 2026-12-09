## ADDED Requirements

### Requirement: Documents record their embedding model
Each document SHALL record the embedding model id that produced its chunks' vectors, written by `ingest` from the configured `PLUMBLINE_EMBEDDINGS`.

#### Scenario: Recorded at indexing
- **GIVEN** a document indexed under embedding model A
- **WHEN** it is read from the database
- **THEN** its recorded embedding model is A

#### Scenario: Migration
- **GIVEN** an existing database with documents and no recorded model
- **WHEN** the migration runs
- **THEN** the new column is added as NULL, the migration is reversible, and it reads no app configuration

#### Scenario: Drift
- **GIVEN** the new column
- **WHEN** the datamodel drift check runs
- **THEN** `datamodel/models/plumbline/` mirrors the migration

### Requirement: Startup fill
On start, when an embedding model is configured, the app SHALL set every document with no recorded model to the configured model once, and log how many it set.

#### Scenario: NULL rows filled
- **GIVEN** documents with a NULL model and a configured embedding model
- **WHEN** the app starts
- **THEN** it sets those rows to the configured model once and logs the count, and a later start with a different model detects the mismatch

#### Scenario: Fill skipped
- **GIVEN** the database is unreachable at start
- **WHEN** the fill is skipped
- **THEN** the rows stay NULL, are reported as `unrecorded`, and the next successful start fills them

### Requirement: One mismatch rule
A mismatch SHALL exist when any recorded (non-NULL) embedding model differs from the configured one, compared as exact strings. NULL rows SHALL be left out; an empty library SHALL never be a mismatch. Uploads and the status endpoint SHALL use the same rule.

#### Scenario: Mixed library
- **GIVEN** documents recorded under A and under B, with A configured
- **WHEN** the mismatch rule is evaluated
- **THEN** it is a mismatch

#### Scenario: Empty library
- **GIVEN** no documents
- **WHEN** the mismatch rule is evaluated
- **THEN** it is not a mismatch

#### Scenario: Exact ids
- **GIVEN** documents recorded under `ollama:nomic-embed-text` and `ollama:nomic-embed-text:latest` configured
- **WHEN** the mismatch rule is evaluated
- **THEN** it is a mismatch (documented: write the id the same way)

### Requirement: Uploads refused on a mismatch
When a mismatch exists, indexing a new document (upload or samples) SHALL be refused with HTTP 409 and body `{"detail", "code": "embedding_model_mismatch"}`, before any parse, embedding or write. The detail SHALL name both models and the two fixes.

#### Scenario: Upload refused
- **GIVEN** documents recorded under model A and the app configured with model B of the same dimension
- **WHEN** a new document is uploaded
- **THEN** the response is 409 with `code` `embedding_model_mismatch`, the detail names A and B and says to switch the setting back or delete and re-upload the documents, and nothing is stored

#### Scenario: Samples refused
- **GIVEN** the same mismatch
- **WHEN** the person indexes the sample documents
- **THEN** the same 409 is returned

#### Scenario: Other errors unchanged
- **GIVEN** any existing error response
- **WHEN** it is returned after this change
- **THEN** its body has no `code` field and is byte-identical to before

### Requirement: Embedding status endpoint
`GET /models/embeddings/status` SHALL return `{status: "ok" | "mismatch", configured, indexed, unrecorded}` from the database only, without calling a model.

#### Scenario: Status reports a mismatch
- **GIVEN** documents recorded under A, two documents with NULL, and B configured
- **WHEN** the endpoint is called
- **THEN** it returns `status` `mismatch`, `configured` B, `indexed` [A] and `unrecorded` 2

### Requirement: The app tells the person
The chat page SHALL show a banner on a mismatch, and the upload screen SHALL show the 409 clearly; both name the models and the two fixes, and chat stays usable.

#### Scenario: Chat banner
- **GIVEN** a mismatch
- **WHEN** the chat page loads
- **THEN** a banner says the documents were indexed with A but B is configured, that answers may be poor until the person switches back or deletes and re-uploads the documents, and chat still works

#### Scenario: Upload screen
- **GIVEN** a mismatch
- **WHEN** the person uploads a document
- **THEN** the upload screen shows both models and what to do, chosen by the error's `code`, not its message text
