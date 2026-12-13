## ADDED Requirements

### Requirement: Logo links to a new chat

In the expanded sidebar, the logo and name SHALL be one link to `/`, named "Plumbline, new chat", with a decorative image. A plain click SHALL start an empty new chat exactly as New chat does, including when the current path is already `/`. A modified click SHALL be left to the browser. It SHALL be one tab stop with the sidebar items' focus ring and hover background, and SHALL stay separate from the collapse button. The collapsed sidebar SHALL NOT change.

#### Scenario: Click the logo

- **GIVEN** the expanded sidebar and an open chat
- **WHEN** the person clicks the logo or the name
- **THEN** they land on an empty new chat, the same as with New chat

#### Scenario: Already on the new-chat path

- **GIVEN** the path is `/` and a chat is open there
- **WHEN** the person clicks the logo
- **THEN** the chat resets to empty

#### Scenario: Keyboard and screen reader

- **GIVEN** keyboard use
- **WHEN** the person tabs to the link and presses Enter
- **THEN** it is one tab stop with a visible focus ring, its name is "Plumbline, new chat", and it starts a new chat

#### Scenario: Modified click

- **GIVEN** a Ctrl, Cmd, Shift or middle-button click on the link
- **WHEN** it happens
- **THEN** the browser opens `/` in a new tab or window, and the current chat is untouched

#### Scenario: Held delete pending

- **GIVEN** a held delete (#212)
- **WHEN** the person clicks the logo
- **THEN** the held delete is sent at once

#### Scenario: Drawer

- **GIVEN** the sidebar open as the phone drawer
- **WHEN** the person taps the logo
- **THEN** an empty new chat opens and the drawer closes
