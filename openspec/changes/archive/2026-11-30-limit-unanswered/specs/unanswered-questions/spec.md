## MODIFIED Requirements

### Requirement: Unanswered list endpoint

`GET /unanswered` SHALL return refused answers and answers rated thumbs down, grouped by question after ignoring case and extra spaces. Each group SHALL carry an opaque `id`, the latest question text, the count and last date of in-range events, the latest event's reason, `dismissed_at` (null when not dismissed) and `count_since_dismissed` (in-range events after `dismissed_at`, 0 when not dismissed). It SHALL accept `days` of 7, 30 or 90 (omitted means all time), SHALL return 422 for any other value, and SHALL NOT include retrieval scores, confidence, answer text or internal ids. It SHALL accept `dismissed`: `false` (the default) returns only groups that are not dismissed, `true` returns only dismissed groups. It SHALL return at most the 100 newest groups by last asked date. The response SHALL also carry `counts` with the full number of open and of dismissed groups for the same range, whichever `dismissed` value was requested and regardless of the limit.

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

#### Scenario: New fields expose nothing internal

- **GIVEN** the new fields
- **WHEN** `GET /unanswered` responds
- **THEN** there are no internal ids, scores or answer text

### Requirement: Unanswered page

An Unanswered page SHALL show one row per group with the question, "Asked N times", the last date, the reason as text and an Add a document link. It SHALL offer a range filter of Last 7, 30 and 90 days and All time, defaulting to Last 30 days, and an empty state when nothing is listed. The Open and Dismissed tabs SHALL each show their number of groups for the selected range. A dismissed row SHALL show its dismissal date and, when the question was asked again after dismissal, the number of asks since. When the current tab has more groups than are listed, the page SHALL say "Showing the 100 most recent of N".

#### Scenario: Empty state

- **GIVEN** no refused or wrong answers
- **WHEN** the page opens
- **THEN** an empty state explains what will appear here

#### Scenario: Add a document

- **GIVEN** a row
- **WHEN** the person clicks Add a document
- **THEN** the Documents page opens

#### Scenario: Keyboard, themes and contrast

- **GIVEN** the page
- **WHEN** used by keyboard, in light and dark mode
- **THEN** every control is reachable, reasons are text and not colour alone, and text meets 4.5:1 contrast

#### Scenario: Tab counts

- **GIVEN** open and dismissed questions
- **WHEN** the Unanswered page loads
- **THEN** each tab shows its number of groups for the selected range

#### Scenario: Asked again after dismissal

- **GIVEN** a dismissed question asked again after it was dismissed
- **WHEN** the Dismissed tab is open
- **THEN** its row shows the dismissal date and the count of asks since

#### Scenario: Not asked again after dismissal

- **GIVEN** a dismissed question never asked again
- **WHEN** the Dismissed tab is open
- **THEN** its row shows the dismissal date and no "since dismissed" text

#### Scenario: More groups than the limit

- **GIVEN** more groups than the limit
- **WHEN** the page loads
- **THEN** it shows the newest groups up to the limit and says how many exist

#### Scenario: Fewer groups than the limit

- **GIVEN** fewer groups than the limit
- **WHEN** the page loads
- **THEN** nothing changes

### Requirement: Entry points from the sidebar and the chat

The sidebar SHALL show an Unanswered item with the number of groups in the last 30 days that are not dismissed, taken from `counts` so it is the true number past the list limit, refreshed after each chat answer. A refused answer in the chat SHALL link to the Unanswered page with the text "Added to Unanswered", including when the question is dismissed.

#### Scenario: Refusal links and the count updates

- **GIVEN** a refused question
- **WHEN** the answer appears in the chat
- **THEN** the chat links to the Unanswered page and the sidebar count updates

#### Scenario: Sidebar count excludes dismissed questions

- **GIVEN** dismissed questions
- **WHEN** the sidebar loads
- **THEN** its Unanswered count excludes them

#### Scenario: Sidebar count past the limit

- **GIVEN** more groups than the limit
- **WHEN** the sidebar loads
- **THEN** its Unanswered count is still the true number
