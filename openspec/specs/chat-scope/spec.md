# chat-scope Specification

## Purpose

Scoping a chat to chosen collections: retrieval filters before ranking, the scope is recorded with each answer and restored with a saved conversation, a scoped refusal offers Search all documents instead, and the scope dropdown is accessible. Introduced by the `scope-chat-collections` change (issue #72).

## Requirements

### Requirement: Scoped retrieval

When a chat request names collections, retrieval SHALL consider only passages from documents in those collections, filtering before ranking. Documents in no collection SHALL be searched only with All documents. With All documents, retrieval SHALL behave exactly as before, and the abstention threshold SHALL be unchanged.

#### Scenario: Scoped answer

- **GIVEN** a chat scoped to "HR Policies"
- **WHEN** a question is answered
- **THEN** every citation comes from a document in HR Policies, and the answer shows "Searched: HR Policies"

#### Scenario: No passage from outside the scope

- **GIVEN** retrieval tests
- **WHEN** a scoped search runs over documents in and out of the scope
- **THEN** no passage from outside the scope is returned

#### Scenario: All documents unchanged

- **GIVEN** All documents
- **WHEN** the eval runs
- **THEN** there is no regression against the baseline (AGENTS.md rule 4), with the results recorded in `verification.md`

### Requirement: Scoped refusal and fallback

A refusal in a scoped chat SHALL name the scope and offer "Search all documents instead", which SHALL ask the same question again as a new turn with All documents without changing the chat's scope. When the scope's collections hold no documents, the chat SHALL say so and offer All documents instead of refusing, and SHALL record nothing. Refusals recorded with a scope SHALL NOT appear on the Unanswered page.

#### Scenario: Answer only outside the scope

- **GIVEN** a scoped chat and a question only answered by a document outside the scope
- **WHEN** it is asked
- **THEN** the assistant refuses, names the scope, and offers Search all documents instead

#### Scenario: Search all documents instead

- **GIVEN** that refusal
- **WHEN** the person clicks Search all documents instead
- **THEN** the same question is asked with All documents, and the chat's scope does not change

#### Scenario: Empty scope

- **GIVEN** a scope whose collections are later deleted or emptied
- **WHEN** the next question is asked
- **THEN** the chat says the scope has no documents and offers All documents, instead of refusing silently

#### Scenario: Scoped refusal not on Unanswered

- **GIVEN** a question refused inside a scope
- **WHEN** the Unanswered page loads
- **THEN** that refusal is not listed

### Requirement: Scope recorded and restored

Each answer SHALL record the scope it was asked with, copied at answer time. A saved conversation SHALL keep its scope, and reopening it SHALL restore the scope.

#### Scenario: History unchanged by rename or delete

- **GIVEN** an answer recorded with a scope
- **WHEN** its collection is renamed or deleted
- **THEN** the recorded scope is unchanged

#### Scenario: Reopen a scoped chat

- **GIVEN** a saved chat scoped to "HR Policies"
- **WHEN** the person reopens it
- **THEN** the scope is HR Policies

### Requirement: Accessible scope dropdown

The scope dropdown SHALL open and close from the keyboard, announce its choices, and meet 4.5:1 text contrast in both themes. The composer SHALL show the active scope as a chip.

#### Scenario: Keyboard and contrast

- **GIVEN** the scope dropdown
- **WHEN** used by keyboard, in light and dark mode
- **THEN** it opens and closes from the keyboard, choices are announced, and text meets 4.5:1 contrast
