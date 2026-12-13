# chat-ui Specification

## Purpose

What the chat interface shows and lets a user do: empty state, markdown answers, stop/copy/regenerate, scrolling, citations, upload, accessibility and theming. Introduced by the `assistant-ui-styled-chat` change (issue #3, ADR 0003).
## Requirements
### Requirement: Empty-state welcome and suggestions

The chat SHALL show a welcome message when the thread has no messages. Below it, it SHALL show the starter questions the server returns for the chat's current scope (up to three, each captioned with its document's title), and none when the server returns none or the request fails; no fixed or generic prompt SHALL take their place. Switching the scope of an empty chat SHALL replace the questions with those of the new scope without a reload. While an empty chat with documents has received an empty list, the chat SHALL refetch at most three more times (about 10, 30 and 60 seconds later) and stop as soon as questions arrive, the chat gets a message, the scope changes or the chat closes. Selecting a suggestion SHALL send it as the user's question in the scope it was shown for. Once the thread has a message, no starter questions SHALL appear.

#### Scenario: Empty thread shows welcome and suggestions

- **GIVEN** an empty thread and stored starter questions for its scope
- **WHEN** the page loads
- **THEN** a welcome message and those questions are shown, each with its document's title as a muted caption

#### Scenario: Selecting a suggestion sends it

- **GIVEN** an empty thread showing suggestions for collection X
- **WHEN** the user activates a suggestion by mouse or keyboard
- **THEN** that question is sent with scope X and the conversation replaces the welcome state

#### Scenario: Collection scope

- **GIVEN** a collection is selected
- **WHEN** the welcome screen shows questions
- **THEN** every question belongs to a document in that collection

#### Scenario: Switching scope on an empty chat

- **GIVEN** an empty chat showing questions for All documents
- **WHEN** the person switches the scope to a collection, and back
- **THEN** the questions are replaced by that collection's without a reload, and switching back restores those for all documents

#### Scenario: No questions, nothing shown

- **GIVEN** no starter questions for the current scope, or a failed request
- **WHEN** an empty chat is shown
- **THEN** no suggestions appear, nothing takes their place, and no error is shown

#### Scenario: No fixed prompts

- **GIVEN** the chat screen, including right after the sample documents are indexed
- **WHEN** it renders
- **THEN** none of the old fixed prompts appear ("Summarise the main points of my documents.", the dates and terms prompts, "Try the sample returns policy")

#### Scenario: Questions arrive while the chat is empty

- **GIVEN** an empty chat with documents whose last response was an empty list
- **WHEN** the question job finishes within about a minute
- **THEN** the questions appear without a new chat, after at most three refetches

#### Scenario: Gone after the first message

- **GIVEN** a chat with at least one message
- **WHEN** the scope is changed
- **THEN** no starter questions appear in that chat

### Requirement: Markdown rendering of answers

Assistant answers SHALL render markdown (headings, lists, code blocks, tables) as formatted elements and SHALL NOT render raw HTML from the answer as HTML.

#### Scenario: Markdown is formatted

- **GIVEN** an assistant answer containing a list, a fenced code block and a table
- **WHEN** it renders
- **THEN** they display as list, code and table elements, not raw markdown text

#### Scenario: Raw HTML is not rendered

- **GIVEN** an assistant answer containing a `<script>` tag or other HTML
- **WHEN** it renders
- **THEN** no element is created from those tags

### Requirement: Stop a streaming answer

While an answer streams, the chat SHALL show a running indicator and a Stop control that halts streaming and keeps the partial answer.

#### Scenario: User stops streaming

- **GIVEN** an answer is streaming
- **WHEN** the user activates Stop
- **THEN** streaming stops and the partial answer stays visible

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

### Requirement: Scroll behaviour

The viewport SHALL follow streaming content while the user is at the bottom, SHALL NOT jump when the user has scrolled up, and SHALL then offer a scroll-to-bottom control.

#### Scenario: User scrolled up during streaming

- **GIVEN** the user has scrolled up in a long thread
- **WHEN** new content arrives
- **THEN** the view does not jump, and a scroll-to-bottom control is shown

### Requirement: Citations with answers

Each assistant answer with citations SHALL show its `[cN]` markers as numbered chips, numbered 1, 2, … in order of first use and linked to one source card each. Each card SHALL show its number, title and locator, and SHALL expand to the quoted text when that text is present. Chips and cards SHALL be reachable by keyboard. An answer without citations SHALL show no sources section. A message none of whose citations has an `id` (saved before passages were stored) SHALL show no markers.

#### Scenario: Answer with citations

- **GIVEN** an assistant answer with `[cN]` markers and matching citations
- **WHEN** it renders
- **THEN** each marker is a numbered chip named "Source N" linking to its card, never the raw id, and each card shows number, title, locator and a chevron

#### Scenario: Chip opens its card

- **GIVEN** a rendered answer with chips
- **WHEN** a chip is activated
- **THEN** its card opens and scrolls into view, and activating a card toggles its passage with `aria-expanded` set correctly

#### Scenario: Restored chat with passages

- **GIVEN** a restored chat saved with passages (#218)
- **WHEN** it renders
- **THEN** chips and cards render and expand like a live answer

#### Scenario: Chat saved before passages were stored

- **GIVEN** a restored chat where no citation has an `id`
- **WHEN** it renders
- **THEN** the `[cN]` markers aren't shown, and the cards show title and locator only, with no expansion

#### Scenario: Invented marker

- **GIVEN** a live or restored answer where one marker has no matching citation but others do
- **WHEN** it renders
- **THEN** that marker renders as plain text

#### Scenario: Source no longer indexed

- **GIVEN** a citation with `indexed === false`
- **WHEN** its card renders
- **THEN** the card shows "Source no longer indexed"

#### Scenario: Abstention shows no sources

- **GIVEN** an assistant answer with an empty citation list
- **WHEN** it renders
- **THEN** no sources section is shown

### Requirement: Upload in the new kit

The upload control SHALL live on the Documents page, not above the chat,
and SHALL keep its behaviour: a labelled file input, and outcomes announced
in a polite live region.

#### Scenario: Upload outcome is announced

- **GIVEN** the person selects a file to upload on the Documents page
- **WHEN** the upload finishes with any outcome
- **THEN** the outcome text appears in a `role="status"` region

#### Scenario: Upload bar is gone

- **GIVEN** this change has landed
- **WHEN** the chat page shows
- **THEN** there is no upload bar or Documents dialog above the chat

### Requirement: Accessible, responsive, themed

The chat SHALL give every control an accessible name and a visible focus indicator, work by keyboard alone, have no horizontal scroll at 375px width, follow the OS light/dark preference, and meet WCAG AA (>= 4.5:1) for every text/background pair in both themes.

#### Scenario: Phone width in either theme

- **GIVEN** a 375px-wide viewport with the OS set to light or dark
- **WHEN** the user uses the chat
- **THEN** there is no horizontal scroll and every text/background pair meets 4.5:1

#### Scenario: Keyboard-only use

- **GIVEN** a keyboard-only user
- **WHEN** they ask a question, stop, copy, regenerate and open a source
- **THEN** every step is reachable with a visible focus indicator

### Requirement: Chat with streamed answers

The frontend SHALL provide a chat built on assistant-ui that sends the
conversation to the backend chat endpoint and renders the answer as it
streams.

#### Scenario: Ask a question

- **WHEN** the user types a question and submits it
- **THEN** the answer appears incrementally in the thread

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

### Requirement: Feedback controls on answers

Each completed assistant message, abstentions included, SHALL offer
thumbs up and thumbs down; thumbs down SHALL offer an optional reason and
comment; the control SHALL show the recorded value. The controls SHALL be
keyboard-usable with accessible names, visible focus rings, and text
meeting 4.5:1 contrast in both themes.

#### Scenario: Keyboard only

- **GIVEN** the feedback controls
- **WHEN** used by keyboard only
- **THEN** they have accessible names and visible focus rings, and text meets 4.5:1 contrast in both themes

#### Scenario: No controls while streaming or on errors

- **GIVEN** an assistant message that is still running or ended with an error
- **WHEN** it is shown
- **THEN** no feedback controls are shown for it
