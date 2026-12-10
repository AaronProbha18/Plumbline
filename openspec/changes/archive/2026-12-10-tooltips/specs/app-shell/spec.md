## ADDED Requirements

### Requirement: Tooltips

The app SHALL use one tooltip component with one provider: a 500 ms delay on first hover and no delay when moving to a neighbouring trigger. Tooltips SHALL open on hover and keyboard focus, close on Esc, blur and pointer leave, and SHALL NOT open on touch. Every icon-only button SHALL have a tooltip with the same words as its `aria-label`, which SHALL stay its accessible name. Text cut off with an ellipsis SHALL show its full text in a tooltip only when cut off. A disabled control with a reason SHALL show the reason. No rendered element SHALL have a `title` attribute.

#### Scenario: Icon-only button

- **GIVEN** an icon-only button
- **WHEN** it is hovered or keyboard-focused
- **THEN** its tooltip shows the same words as its `aria-label`, and the name is unchanged

#### Scenario: Sidebar collapse in both states

- **GIVEN** the sidebar collapse button
- **WHEN** the sidebar is expanded, and when it is collapsed
- **THEN** the button has a tooltip in both states

#### Scenario: Cut-off text

- **GIVEN** a chat title that is cut off, and one that fits
- **WHEN** each is hovered
- **THEN** the cut-off one shows the full text, and the one that fits shows no tooltip

#### Scenario: Disabled controls say why

- **GIVEN** Send with an empty composer, and Re-check all with no open questions or with a re-check running
- **WHEN** hovered or focused
- **THEN** the tooltips read "Type a question to send", "No open questions" and "A re-check is already running"

#### Scenario: Model status

- **GIVEN** the model status pill
- **WHEN** hovered or focused
- **THEN** its reason or detail shows in the tooltip

#### Scenario: Timing and hand-off

- **GIVEN** no tooltip open
- **WHEN** a trigger is hovered, then a neighbouring trigger
- **THEN** the first appears after 500 ms and the second with no delay

#### Scenario: Open and close

- **GIVEN** a trigger
- **WHEN** it gets keyboard focus, then Esc, blur or pointer leave
- **THEN** the tooltip opens, then closes

#### Scenario: Touch

- **GIVEN** a coarse pointer
- **WHEN** a trigger is tapped
- **THEN** no tooltip opens

#### Scenario: Guards

- **GIVEN** the frontend test suite
- **WHEN** an icon-only `<button>` lacks a matching tooltip, or any rendered element has a `title` attribute
- **THEN** a test fails
