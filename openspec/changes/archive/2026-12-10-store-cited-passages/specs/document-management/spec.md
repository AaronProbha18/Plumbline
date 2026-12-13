## MODIFIED Requirements

### Requirement: Delete a document

The system SHALL provide `DELETE /documents/{document_id}`. It SHALL
remove the document and all of its chunks, and clear that document's
passage text from every saved answer that cites it, in one transaction,
and return 204. Saved citations SHALL keep their title and locator. The
UI SHALL ask for confirmation before calling it.

#### Scenario: Delete an indexed document

- **GIVEN** an indexed document
- **WHEN** the person deletes it and confirms
- **THEN** `DELETE /documents/{document_id}` returns 204, and the document and all of its chunks are gone

#### Scenario: Delete clears quoted passages

- **GIVEN** a saved answer citing document D, and another document E
- **WHEN** D is deleted
- **THEN** D's passage text is gone from that answer, its title and locator remain, and E's passages are unchanged

#### Scenario: Unknown or already-deleted id

- **GIVEN** a `document_id` that doesn't exist or was already deleted
- **WHEN** delete is called
- **THEN** the API returns 404 with no internal details
