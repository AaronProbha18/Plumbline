## ADDED Requirements

### Requirement: Undo a chat delete

Deleting a chat SHALL use a held delete with Undo. If the person is viewing that chat, they SHALL move to a new chat when the toast appears, and Undo SHALL bring the chat back and return them to it.

#### Scenario: Delete the open chat, then Undo

- **GIVEN** the person is viewing a chat
- **WHEN** they delete it, then press Undo within 10 s
- **THEN** they were moved to a new chat when the toast appeared, and Undo shows the chat in the list again and opens it

#### Scenario: Delete another chat

- **GIVEN** a chat that isn't open
- **WHEN** the person deletes it
- **THEN** it leaves the list at once, and the open chat doesn't change
