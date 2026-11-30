## MODIFIED Requirements

### Requirement: Unanswered list endpoint

`GET /unanswered` SHALL return refused answers and answers rated thumbs down, grouped by question after ignoring case and extra spaces. Each group SHALL carry an opaque `id`, the latest question text, the count and last date of in-range events, and the latest event's reason. It SHALL accept `days` of 7, 30 or 90 (omitted means all time), SHALL return 422 for any other value, and SHALL NOT include retrieval scores, confidence, answer text or internal ids. It SHALL accept `dismissed`: `false` (the default) returns only groups that are not dismissed, `true` returns only dismissed groups.

#### Scenario: Same question grouped

- **GIVEN** the same question refused three times, differing only in case and spacing
- **WHEN** the Unanswered page opens
- **THEN** it shows one row, "Asked 3 times", with the latest date

#### Scenario: Marked wrong with a reason

- **GIVEN** an answer marked wrong with the reason "wrong source"
- **WHEN** the page opens
- **THEN** its row shows "Marked wrong: wrong source"

#### Scenario: Outside the range

- **GIVEN** a question last asked 40 days ago
- **WHEN** the range is Last 30 days
- **THEN** it is not listed

#### Scenario: Invalid range

- **GIVEN** a request with `days=5`
- **WHEN** it is sent
- **THEN** the API returns 422 with no internal details

### Requirement: Entry points from the sidebar and the chat

The sidebar SHALL show an Unanswered item with the number of groups in the last 30 days that are not dismissed, refreshed after each chat answer. A refused answer in the chat SHALL link to the Unanswered page with the text "Added to Unanswered", including when the question is dismissed.

#### Scenario: Refusal links and the count updates

- **GIVEN** a refused question
- **WHEN** the answer appears in the chat
- **THEN** the chat links to the Unanswered page and the sidebar count updates

#### Scenario: Sidebar count excludes dismissed questions

- **GIVEN** dismissed questions
- **WHEN** the sidebar loads
- **THEN** its Unanswered count excludes them

## ADDED Requirements

### Requirement: Dismiss an unanswered question

`POST /unanswered/{id}/dismiss` SHALL mark the group as dismissed without changing any stored answer or feedback. Later asks of the same question (ignoring case and spacing) SHALL stay hidden while their count still grows. When the group's latest event is "Marked wrong", the request SHALL require a reason of `fixed`, `not_a_problem` or `other`, with an optional note of at most 500 characters, and SHALL store them; without a reason it SHALL return 422. Each row on the Unanswered page SHALL have a Dismiss action.

#### Scenario: Dismiss leaves the list, data unchanged

- **GIVEN** an unanswered question
- **WHEN** the person dismisses it
- **THEN** it leaves the list, and the stored answers and feedback for it are unchanged

#### Scenario: Asked again while dismissed

- **GIVEN** a dismissed question
- **WHEN** someone asks the same question again (ignoring case and spacing) and it is not answered
- **THEN** it stays hidden, and its count still goes up

#### Scenario: Marked wrong needs a reason

- **GIVEN** a "Marked wrong" row
- **WHEN** the person dismisses it
- **THEN** they must pick a reason, and the reason is stored

### Requirement: Restore a dismissed question

A Dismissed filter on the Unanswered page SHALL list dismissed groups, each with a Restore action. `POST /unanswered/{id}/restore` SHALL clear the dismissal, and the group SHALL return to the list with its full count. After a dismiss, the page SHALL offer Undo for a short time, which restores the question.

#### Scenario: Restore returns the full count

- **GIVEN** the Dismissed filter
- **WHEN** the person restores a question
- **THEN** it returns to the list with its full count

#### Scenario: Undo restores the question

- **GIVEN** a question the person has just dismissed
- **WHEN** they choose Undo
- **THEN** the question is restored, and Undo goes away when it is not used within a few seconds

### Requirement: Dismiss and restore errors and accessibility

The dismiss and restore endpoints SHALL return 404 with no internal details for an unknown id. The dismiss, reason and restore controls SHALL have accessible names, visible focus, and text that meets 4.5:1 contrast in both themes.

#### Scenario: Unknown question

- **GIVEN** the dismiss and restore endpoints
- **WHEN** called with an unknown question
- **THEN** they return 404 with no internal details

#### Scenario: Keyboard and contrast

- **GIVEN** the dismiss and restore controls
- **WHEN** used by keyboard
- **THEN** they have accessible names and visible focus, and text meets 4.5:1 contrast in both themes
