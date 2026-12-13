## MODIFIED Requirements

### Requirement: Message actions

Each completed assistant message SHALL offer Copy and Regenerate actions. The actions and the feedback controls SHALL be always visible on every completed answer, not only the last, with no dependence on hover or keyboard focus, so they work on touch screens and no hidden state exists.

#### Scenario: Copy an answer

- **GIVEN** a completed assistant message
- **WHEN** the user activates Copy
- **THEN** the answer text is copied to the clipboard and the control confirms it

#### Scenario: Regenerate an answer

- **GIVEN** a completed assistant message
- **WHEN** the user activates Regenerate
- **THEN** the question is re-sent and the new answer replaces the old one

#### Scenario: Actions on every answer

- **GIVEN** a chat with several completed answers
- **WHEN** the person looks at an earlier answer, with no hover or focus, or on a touch screen
- **THEN** that answer always shows copy, regenerate and feedback, not only the last answer

### Requirement: Upload documents from the UI

The frontend SHALL let the user upload PDF and DOCX files and SHALL show
the outcome: indexed, already indexed, unsupported type, or unreadable
file. The Documents page SHALL have one upload entry: an Upload button in
its header, which opens the file picker, and a compact drop strip that takes a
dropped file. A dropped file SHALL be uploaded and its outcome shown exactly
as for a file chosen with the picker.

#### Scenario: Duplicate upload feedback

- **GIVEN** a file was already indexed
- **WHEN** the user uploads it again
- **THEN** the UI says the document is already indexed

#### Scenario: Unsupported file feedback

- **WHEN** the user uploads a `.png`
- **THEN** the UI shows an error listing the supported types

#### Scenario: Drop an accepted file

- **GIVEN** the Documents page
- **WHEN** the person drops a PDF or DOCX file on the drop strip
- **THEN** it is uploaded like a file chosen with the Upload button, into the selected collection if one is selected, and the same outcome message shows

#### Scenario: Drop a rejected file type

- **GIVEN** the Documents page
- **WHEN** the person drops a file of a type that is not accepted
- **THEN** the same error shows as when that file is chosen with the Upload button
