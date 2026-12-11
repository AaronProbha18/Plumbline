# document-collections Specification

## Purpose

Grouping documents on the Documents page: people create named collections, a document can be in several, and documents in none are Unsorted. Collections organise documents only; retrieval and who can see a document are unchanged. Introduced by the `document-collections` change (issue #71).

## Requirements

### Requirement: Manage collections

People SHALL be able to create, rename and delete collections. A collection SHALL have a name of 1 to 100 characters after trimming, unique ignoring case, and SHALL be named outside the backend by a `col_` public id. The collections list SHALL give each collection's document count.

#### Scenario: Create a collection

- **GIVEN** no collections
- **WHEN** the person creates "HR Policies"
- **THEN** it appears in the panel with 0 documents, and names are unique ignoring case

#### Scenario: Unknown or duplicate

- **GIVEN** the collections endpoints
- **WHEN** called with an unknown collection or a duplicate name
- **THEN** they return 404 or 409 with no internal details, and collections use prefixed public ids

### Requirement: Collection membership

A document SHALL be able to belong to any number of collections. A document in none SHALL be listed as Unsorted. `GET /documents` SHALL list each document's collections. Deleting a collection SHALL NOT delete documents, and deleting a document SHALL remove it from every collection.

#### Scenario: Document in two collections

- **GIVEN** a document
- **WHEN** the person adds it to "HR Policies" and "Onboarding"
- **THEN** it shows both chips and counts in both collections

#### Scenario: Delete a collection

- **GIVEN** a collection with documents
- **WHEN** the person deletes it and confirms
- **THEN** the collection is gone, its documents remain, and any document left in no collection shows as Unsorted

#### Scenario: Delete a document

- **GIVEN** a deleted document
- **WHEN** collections are listed
- **THEN** their counts no longer include it

### Requirement: Collections panel and uploads

The Documents page SHALL show a collections panel with All documents, each collection and its count, and Unsorted. Selecting one SHALL filter the list. An upload while a collection is selected SHALL add the document to it, including a document that was already indexed. Sample documents SHALL arrive Unsorted. Each row SHALL show its collections as chips, and its actions menu SHALL offer a checkbox per collection and a way to create one.

#### Scenario: Filter and upload into a collection

- **GIVEN** a collection selected in the panel
- **WHEN** the person views the list or uploads a file
- **THEN** the list shows only that collection's documents, and the upload joins it

### Requirement: Accessible collections controls

The panel, chips and menus SHALL be reachable by keyboard with a visible focus ring and an accessible name, the current collection SHALL be announced, and text SHALL meet 4.5:1 contrast in both themes.

#### Scenario: Keyboard and contrast

- **GIVEN** the panel, chips and menus
- **WHEN** used by keyboard, in light and dark mode
- **THEN** every control is reachable with a visible focus ring and an accessible name, the current collection is announced, and text meets 4.5:1 contrast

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
