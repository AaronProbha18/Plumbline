## MODIFIED Requirements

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
