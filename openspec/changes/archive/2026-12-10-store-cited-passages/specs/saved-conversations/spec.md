## ADDED Requirements

### Requirement: Restored citations keep their passage

When an answer is saved, each citation SHALL keep the passage text and the citation marker the person saw. A restored citation with text SHALL expand to it like a live citation. A citation saved without text SHALL show title and locator only.

#### Scenario: Saved answer keeps passages

- **GIVEN** a new answer with citations
- **WHEN** it is saved
- **THEN** each stored citation includes the passage text the person saw

#### Scenario: Restored citation expands

- **GIVEN** a restored conversation whose answers were saved with passages
- **WHEN** its turns load
- **THEN** each such citation can be expanded to its passage text

#### Scenario: Answer saved before passages were kept

- **GIVEN** an answer saved before this change
- **WHEN** its conversation is restored
- **THEN** its citations show title and locator only, with no error

## MODIFIED Requirements

### Requirement: Deleted sources are marked

When a conversation is opened, each citation SHALL say whether its document is still indexed, and the answer SHALL still show. A citation whose document was deleted SHALL carry no passage text.

#### Scenario: Cited document deleted

- **GIVEN** a conversation whose cited document was deleted
- **WHEN** it is opened
- **THEN** the answer still shows, and the citation shows title, locator and "Source no longer indexed", with no passage text
