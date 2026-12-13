# data-retention Specification

## Purpose
TBD - created by archiving change delete-everything. Update Purpose after archive.
## Requirements
### Requirement: Delete everything

The system SHALL provide `POST /data/delete-everything`, taking `confirm` and `include_documents`. When `confirm` equals `delete everything`, it SHALL delete, in one transaction, all conversations, answers, feedback, unanswered questions and finished jobs, and, if `include_documents` is true, all documents with their chunks, collection membership and starter questions. It SHALL keep collections and queued or running jobs. It SHALL return the per-table counts, using public ids and no internal detail. Any other `confirm` SHALL return 422 and delete nothing.

#### Scenario: History deleted, documents kept

- **GIVEN** stored conversations, answers, feedback and unanswered questions
- **WHEN** the action is confirmed without "Also delete documents"
- **THEN** all of them are gone, documents and chunks are untouched, and the chat starts empty

#### Scenario: Documents too

- **GIVEN** the action with "Also delete documents"
- **WHEN** it is confirmed
- **THEN** documents, chunks, collection membership and starter questions are removed as well, and collections remain, empty

#### Scenario: No confirmation, no delete

- **GIVEN** a request without `confirm`, or with any other value
- **WHEN** it is sent
- **THEN** it returns 422 with a safe message, and nothing is deleted

#### Scenario: Not JSON, no delete

- **GIVEN** a request with `Content-Type: text/plain` whose body is valid JSON with the right `confirm`
- **WHEN** it is sent
- **THEN** it returns 422, and nothing is deleted

#### Scenario: Active job survives

- **GIVEN** a `recheck_all` or `starter_questions` job that is queued or running
- **WHEN** delete-everything runs
- **THEN** the job's row stays and the job finishes without failing, and a new job of that kind can't start while it is active
- **AND** a `recheck_all` job counts the missing questions as failed, and a `starter_questions` job skips the deleted documents and writes no questions for them

#### Scenario: Safe response

- **GIVEN** the action's response
- **WHEN** it is returned
- **THEN** it holds counts only, and its model is covered by the OpenAPI fixture and `test_response_bytes.py`

### Requirement: Finished jobs are pruned

When a job ends as `succeeded` or `failed`, the system SHALL keep only the 20 most recent finished rows of that kind, in the same transaction, and SHALL NOT delete queued or running rows.

#### Scenario: Pruned on finish

- **GIVEN** 20 finished jobs of one kind
- **WHEN** another job of that kind finishes
- **THEN** 20 finished rows remain, the oldest is gone, and queued or running rows are untouched

#### Scenario: Interrupted at startup

- **GIVEN** a running job when the app restarts
- **WHEN** it is marked failed at startup
- **THEN** the same pruning applies

### Requirement: Settings page with Your data

The app SHALL have a Settings page whose one section, "Your data", shows a danger card listing exactly what is deleted and kept, an "Also delete documents" choice, and that the feedback-candidates file is not touched. The delete button SHALL open an alertdialog where the person types `delete everything` to enable deletion. Focus SHALL start in the field, and Escape or Cancel SHALL close it with nothing deleted. After the delete, the app SHALL show a success message and an empty new chat.

#### Scenario: Confirm by typing

- **GIVEN** the confirm dialog
- **WHEN** the field doesn't equal `delete everything`
- **THEN** the delete button is disabled; when it does, the button deletes

#### Scenario: Cancel

- **GIVEN** the open dialog
- **WHEN** the person presses Escape or Cancel
- **THEN** it closes and no request is sent

#### Scenario: After the delete

- **GIVEN** a confirmed delete
- **WHEN** it succeeds
- **THEN** a success message shows, and the app opens an empty new chat
