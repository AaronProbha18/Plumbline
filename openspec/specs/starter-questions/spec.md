# starter-questions Specification

## Purpose

Writing up to three starter questions per uploaded document in a background job, checking each against retrieval so it would not lead to a refusal, and serving them from `GET /starter-questions`. Introduced by the `starter-questions` change (issue #144).
## Requirements
### Requirement: Questions are written per document by a background job

After an ingest that creates a document, the system SHALL queue a `starter_questions` job without delaying the upload response. The job SHALL process every unprocessed document, writing 0-3 questions per document, each from a specific passage of it, in one chat-model call per document. It SHALL NOT change the document, its chunks or its embeddings.

#### Scenario: Questions stored for an indexed document

- **GIVEN** a document has been indexed
- **WHEN** its question job finishes
- **THEN** 0-3 questions are stored for it, each with the passage it was written from, and the document, its chunks and its embeddings are unchanged

#### Scenario: Upload does not wait

- **GIVEN** an upload that creates a document
- **WHEN** the upload responds
- **THEN** the starter-questions job is queued, not finished

#### Scenario: Duplicate upload

- **GIVEN** an upload of a file whose content is already indexed
- **WHEN** it completes
- **THEN** no job is submitted

#### Scenario: Document uploaded during a run

- **GIVEN** a starter-questions job is running
- **WHEN** a document is uploaded and the job finishes
- **THEN** that document is processed

### Requirement: Each question is checked before it is stored

A question SHALL be dropped if its passage tag is not one of the passage numbers sent, it repeats a passage word for word, or it repeats an earlier question of the same reply (compared case-insensitively, ignoring extra whitespace; the first is kept). Otherwise it SHALL be stored only if retrieval over all documents scores its top result at or above `PLUMBLINE_ABSTAIN_THRESHOLD` and returns the passage it was written from. The check SHALL make no model call.

#### Scenario: Untrusted passage tag

- **GIVEN** a model reply with a question tagged with a passage number that was not sent, or a question copied from a passage
- **WHEN** it is parsed
- **THEN** that question is dropped before the retrieval check

#### Scenario: Passage tag at either end of a line

- **GIVEN** a model reply whose question lines carry the passage tag at the start (`[1] question`) or at the end (`question [1]`), and a line with two tags
- **WHEN** it is parsed
- **THEN** the lines with one tag at either end are kept with that passage, and the line with two tags is dropped

#### Scenario: Retrieval check

- **GIVEN** a generated question
- **WHEN** it is checked
- **THEN** it is stored only if the top score clears the threshold and its source passage is among the retrieved passages

#### Scenario: Sample questions are answerable

- **GIVEN** each stored question for the sample documents, with a faked model
- **WHEN** it is asked in the chat
- **THEN** it is answered with citations, not refused

### Requirement: Each document is processed once

The system SHALL record that a document was processed separately from whether it has questions. A sweep SHALL pick only documents not yet processed, and SHALL attempt each at most once. A document processed with zero kept questions SHALL count as processed. A document whose processing failed SHALL stay unprocessed, with its failed attempts counted, until the third failed attempt, after which it SHALL count as processed and be skipped. One failing document SHALL NOT fail the job or stop the other documents from being processed. A model or embeddings server that cannot be reached (connection refused, connection timeout) SHALL fail the job and count against no document; a read timeout on one document SHALL count against that document only.

#### Scenario: Zero kept questions

- **GIVEN** a document whose generated questions all fail the check
- **WHEN** later sweeps run
- **THEN** it is marked processed and never sent to the model again

#### Scenario: Model unreachable

- **GIVEN** the model or embeddings server cannot be reached (connection refused or connection timeout) while a document is being processed
- **WHEN** the job fails
- **THEN** the job ends `failed` with a fixed message, no document's failed-attempt count changes, every document stays indexed and usable, the unfinished ones stay unprocessed and the next sweep retries them, and documents finished earlier in the run stay processed

#### Scenario: One document keeps failing

- **GIVEN** a document whose processing fails for a reason other than an unreachable server (for example a read timeout), and older unprocessed documents
- **WHEN** the job runs
- **THEN** the failure is logged and counted against that document only, the older documents are processed in the same job, the job succeeds, and the failing document is attempted once in that job

#### Scenario: Skipped after three failed attempts

- **GIVEN** a document whose processing fails on every attempt
- **WHEN** three sweeps run and then a fourth
- **THEN** after the first and second it is still unprocessed and retried; after the third it counts as processed with no questions; the fourth makes no model call for it

#### Scenario: A failed attempt, then a success

- **GIVEN** a document that failed once
- **WHEN** a later sweep processes it successfully
- **THEN** its questions are stored and it counts as processed

#### Scenario: Only unprocessed documents

- **GIVEN** processed and unprocessed documents
- **WHEN** a sweep picks documents
- **THEN** it picks only the unprocessed ones

### Requirement: Starter questions are served per scope

`GET /starter-questions` SHALL return up to three questions from different documents in the given scope (none means all documents; otherwise `col_` public ids resolved with the chat's scope rule), newest documents first, picked afresh on each call. Each question SHALL carry its document's public id and title. Deleting a document SHALL delete its questions.

#### Scenario: At most three, from different documents

- **GIVEN** stored questions for several documents
- **WHEN** the endpoint is called
- **THEN** at most three are returned, no two from the same document, newest documents first

#### Scenario: No questions in scope

- **GIVEN** no stored questions for the scope (the job has not finished, none passed the check, or the collection's documents have none)
- **WHEN** the endpoint is called
- **THEN** it returns `{"questions": []}` with status 200, pinned by a byte case

#### Scenario: Collection scope

- **GIVEN** a collection
- **WHEN** the endpoint is called with it
- **THEN** every question returned belongs to a document in that collection

#### Scenario: Document in two collections

- **GIVEN** a document in two collections
- **WHEN** the endpoint is called for either collection
- **THEN** that document's questions can be returned for both

#### Scenario: Title carried

- **GIVEN** any question the endpoint returns
- **WHEN** it is serialized
- **THEN** it carries the title and public id of its document, and no internal id

#### Scenario: Deleted document

- **GIVEN** a document is deleted
- **WHEN** the endpoint is next called
- **THEN** none of its questions are returned

#### Scenario: No internals

- **GIVEN** the job's error text and the stored questions
- **WHEN** shown to the user
- **THEN** they contain no paths, tracebacks or internal details

### Requirement: The sweep is submitted once at startup

When the API starts, after failing the jobs the previous run left active, the system SHALL submit the `starter_questions` job once if any document is unprocessed, and SHALL submit nothing otherwise. The check SHALL run only if that recovery succeeded, and SHALL wait at most as long as recovery for a database connection. Startup SHALL NOT wait for the job, and a failure of the check or the submit SHALL be logged and SHALL NOT stop the app.

#### Scenario: Unprocessed documents at startup

- **GIVEN** unprocessed documents exist
- **WHEN** the app starts
- **THEN** a `starter_questions` job is queued and processes them

#### Scenario: Nothing to process

- **GIVEN** every document is already processed
- **WHEN** the app starts
- **THEN** no new job row is created

#### Scenario: Sweep interrupted by a restart

- **GIVEN** a `running` `starter_questions` job row and unprocessed documents when the app starts
- **WHEN** startup finishes
- **THEN** that row is `failed` and a new sweep is queued

#### Scenario: Recovery failed

- **GIVEN** recovery of interrupted jobs fails at startup
- **WHEN** the app starts
- **THEN** the check is not attempted and the app starts

#### Scenario: Slow connection

- **GIVEN** getting a connection for the check times out
- **WHEN** the app starts
- **THEN** startup finishes within the recovery wait plus a small margin, and the failure is logged

#### Scenario: Submit fails

- **GIVEN** the submit at startup raises
- **WHEN** the app starts
- **THEN** the app still starts, and the failure is logged with its stack trace
