## ADDED Requirements

### Requirement: May be answered now

`GET /unanswered` SHALL mark a group `may_be_answered` when a document was added after both the group's last event and its last re-check. Uploads SHALL NOT remove any group. The Unanswered page SHALL show "May be answered now" on marked open rows.

#### Scenario: Upload marks rows, removes none

- **GIVEN** open unanswered questions
- **WHEN** a document is uploaded
- **THEN** those rows show "May be answered now", and none is removed

### Requirement: Re-check a question

`POST /unanswered/{id}/recheck` SHALL ask the group's question through the same answer pipeline as the chat without recording an answer, conversation or conversation turn. A cited answer SHALL mark the question resolved, storing the first citation's document and the time, and the list SHALL then hide it. A refusal SHALL keep the row and clear its mark without changing its ask count. It SHALL return 404 with no internal details for an unknown or dismissed id, and 503 with no internal details when the answer pipeline fails, writing nothing.

#### Scenario: Now answered

- **GIVEN** a row
- **WHEN** the person re-checks it and the assistant now answers with a citation
- **THEN** the row leaves the list and stores the resolving document and the date

#### Scenario: Still not answered

- **GIVEN** a row
- **WHEN** the person re-checks it and it is still not answered
- **THEN** the row stays, its mark clears, and its ask count does not change

#### Scenario: Nothing recorded

- **GIVEN** a re-check
- **WHEN** it finishes
- **THEN** no answer, conversation or conversation turn was recorded

### Requirement: Re-check all

The Unanswered page SHALL offer Re-check all, which re-checks open rows one at a time from the page, shows and announces progress, shows an error on a row whose re-check fails and continues, and stops when the person leaves the page. The rest of the app SHALL stay usable during the run.

#### Scenario: One at a time with progress

- **GIVEN** Re-check all
- **WHEN** it runs
- **THEN** questions are checked one at a time with progress shown, and the person can keep using the app

### Requirement: Resolved questions return only on a new failure

A resolved question SHALL stay hidden until it has an unanswered event newer than its resolution. Deleting the resolving document SHALL NOT bring it back by itself.

#### Scenario: Resolving document deleted

- **GIVEN** a resolved question whose resolving document is deleted
- **WHEN** nothing else happens
- **THEN** it does not reappear, and it reappears only if asked again and not answered

### Requirement: Re-check accessibility

The Re-check and Re-check all controls SHALL have accessible names and visible focus, progress SHALL be announced to assistive technology, and their text SHALL meet 4.5:1 contrast in both themes.

#### Scenario: Keyboard and contrast

- **GIVEN** the re-check controls
- **WHEN** used by keyboard
- **THEN** they have accessible names and visible focus, progress is announced, and text meets 4.5:1 contrast in both themes
