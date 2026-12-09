## MODIFIED Requirements

### Requirement: Message actions

Each completed assistant message SHALL offer Copy and Regenerate actions. The actions and the feedback controls SHALL show on every completed answer, not only the last, and SHALL be visible on hover and keyboard focus, and always on touch screens.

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
- **WHEN** the person hovers or focuses an earlier answer, or uses a touch screen
- **THEN** that answer shows copy, regenerate and feedback, not only the last answer
