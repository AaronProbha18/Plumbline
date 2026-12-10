## MODIFIED Requirements

### Requirement: Chats section in the sidebar

The sidebar SHALL show a **Chats** section listing conversations, and SHALL hide it when there are none. It SHALL be usable by keyboard and meet the shell's contrast rules. A row's Rename and Delete actions SHALL be visible on hover and keyboard focus, and always on touch screens.

#### Scenario: No conversations

- **GIVEN** no conversations
- **WHEN** the app opens
- **THEN** the Chats section is hidden

#### Scenario: Accessible list

- **GIVEN** the list
- **WHEN** used by keyboard, in light and dark mode
- **THEN** each row is reachable with an accessible name, the current one is announced (`aria-current="page"`), and text meets 4.5:1 contrast

#### Scenario: Row actions are reachable

- **GIVEN** a chat row
- **WHEN** the person hovers it, focuses it by keyboard, or uses a touch screen
- **THEN** its Rename and Delete actions are visible
