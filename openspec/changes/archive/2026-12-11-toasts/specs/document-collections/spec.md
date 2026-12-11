## ADDED Requirements

### Requirement: Undo a collection delete

Deleting a collection SHALL use a held delete with Undo. While it is held, the collection SHALL be hidden from the Documents panel and from the chat scope menu. If the chat scope has it selected, the scope SHALL reset to "All documents" when the toast appears, and Undo SHALL put the selection back.

#### Scenario: Selected in the chat scope

- **GIVEN** the chat scope has collection X selected
- **WHEN** X is deleted, then Undo is pressed within 10 s
- **THEN** the scope showed "All documents" and X was missing from the scope menu while the delete was held, and after Undo X is back and selected again

#### Scenario: Hidden while held

- **GIVEN** a collection delete that is held
- **WHEN** the person opens the Documents panel or the scope menu
- **THEN** the collection isn't listed
