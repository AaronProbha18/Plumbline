# app-shell Specification

## Purpose

How the app is laid out and navigated: the sidebar, a URL for each page, keeping the chat while moving between pages, collapsing the sidebar and the narrow-window drawer, and keyboard accessibility of the shell. Introduced by the `app-shell-sidebar` change (issue #33).
## Requirements
### Requirement: Sidebar navigation

The app SHALL show a persistent left sidebar holding, top to bottom: the
Plumbline logo and a collapse button; New chat; a Knowledge group with
Documents (showing the document count) and "Connectors and quality", which
links to the Connectors page; and a link to the docs. There SHALL be no
separate Quality item, no Insights group, no quality state in the sidebar
and no quality dialog. The sidebar SHALL mark the current page.

#### Scenario: Open Documents from the sidebar

- **GIVEN** the app is open
- **WHEN** the person clicks Documents in the sidebar
- **THEN** the Documents page shows at `/app/documents`, and the sidebar marks Documents as the current page

#### Scenario: Open Connectors and quality from the sidebar

- **GIVEN** the app is open
- **WHEN** the person activates "Connectors and quality" in the sidebar
- **THEN** the Connectors page shows at `/app/connectors`, the sidebar marks that item as the current page, and no quality dialog exists

#### Scenario: Quality opens its dialog

- **GIVEN** this change has landed
- **WHEN** the person looks for the quality results in the sidebar
- **THEN** there is no Quality item, no Insights group and no quality dialog, and exactly one link, "Connectors and quality", goes to `/app/connectors`

### Requirement: Page URLs

Each page SHALL have its own URL (chat at `/`, Documents at
`/app/documents`, Connectors at `/app/connectors`). Browser back and forward
SHALL move between pages, and loading a page URL directly SHALL show that
page.

#### Scenario: Back returns to the chat

- **GIVEN** the person moved from the chat to Connectors
- **WHEN** they press the browser's back button
- **THEN** the chat shows at `/`

#### Scenario: Shared link in production

- **GIVEN** the backend serves the built UI
- **WHEN** a browser requests `/app/connectors` directly
- **THEN** the response is the UI's `index.html`, and the Connectors page shows

#### Scenario: API paths are not affected

- **GIVEN** the backend serves the built UI
- **WHEN** a client requests `GET /connectors`, `GET /documents` or an unknown path outside `/app/`
- **THEN** the API answers as before, and no `index.html` is returned for it

### Requirement: Chat survives navigation

The current conversation SHALL stay open while the person moves between pages.
New chat SHALL open an empty conversation and SHALL keep the previous one in
the Chats list.

#### Scenario: Return to an unchanged chat

- **GIVEN** a chat with answers
- **WHEN** the person opens Documents and then returns to the chat
- **THEN** the chat is unchanged

#### Scenario: New chat clears it

- **GIVEN** a chat with answers
- **WHEN** the person activates New chat
- **THEN** the chat page shows an empty thread, and the previous conversation stays in the Chats list

### Requirement: Collapsible and responsive sidebar

Below about 768 px the sidebar SHALL be hidden behind a menu button and the
main area SHALL use the full width. No bar SHALL hold only the menu button,
and the app name SHALL stay visible. At 768 px and wider, the collapse button
SHALL shrink the sidebar to icons, and the choice SHALL survive a reload.

#### Scenario: Narrow window

- **GIVEN** a window narrower than about 768 px
- **WHEN** the app loads
- **THEN** the sidebar collapses behind a menu button, the main area uses the full width, the app name is visible, and no bar holds only the menu button

#### Scenario: Collapse persists

- **GIVEN** the collapse button
- **WHEN** the person presses it and reloads the page
- **THEN** the sidebar is still collapsed to icons

### Requirement: Accessible shell

Every sidebar and page control SHALL be reachable by keyboard, have an
accessible name and a visible focus ring, the current page SHALL be
announced (`aria-current="page"`), and text SHALL meet 4.5:1 contrast in
light and dark mode.

#### Scenario: Keyboard only

- **GIVEN** the sidebar and pages
- **WHEN** used by keyboard only
- **THEN** every control is reachable, has an accessible name and a visible focus ring, the current page is announced, and text meets 4.5:1 contrast in light and dark mode

### Requirement: Running chat model in the sidebar footer

`GET /health` SHALL return `chat_model`: the backend's configured chat model id, or `null` when none is configured. The sidebar footer SHALL show that id when it is present, as a card above the Docs link labelled Model, with a status from `GET /models/chat/status`: Checking until the first result, then Active or Unavailable with its reason in the tooltip and accessible name. The status SHALL be shown in words, not colour alone, and re-checked on load, every 60 seconds, and after a failed chat answer. No UI text SHALL say "Configured". When `chat_model` is `null`, or `/health` fails, the footer SHALL show nothing in its place and no error.

#### Scenario: Footer shows the configured model

- **GIVEN** the backend runs with a chat model configured
- **WHEN** the app loads
- **THEN** the sidebar footer shows that model's name

#### Scenario: Active model

- **GIVEN** the configured chat model is reachable
- **WHEN** the sidebar loads
- **THEN** the Model card shows "Active"

#### Scenario: Unavailable model

- **GIVEN** the model provider is stopped or unreachable
- **WHEN** the sidebar loads or re-checks
- **THEN** the card shows "Unavailable" with a short reason, and no URL, key or internal detail

#### Scenario: Provider comes back

- **GIVEN** the provider comes back
- **WHEN** the next check runs
- **THEN** the card returns to "Active" without a page reload

#### Scenario: Status announced and readable

- **GIVEN** the card
- **WHEN** used by keyboard and screen reader, in light and dark mode
- **THEN** the status is announced in words, and text meets 4.5:1 contrast

#### Scenario: Model shown as configured

- **GIVEN** a chat model is configured
- **WHEN** the app loads
- **THEN** the footer card above Docs is labelled Model and shows its checked status, and no UI text says "Configured"

#### Scenario: No model name available

- **GIVEN** no model name is available, because none is configured or `/health` fails
- **WHEN** the app loads
- **THEN** the footer shows nothing in its place and no error

#### Scenario: Health reports the model

- **GIVEN** `PLUMBLINE_LLM` is set
- **WHEN** a client calls `GET /health`
- **THEN** the response is `status: "ok"` with `chat_model` equal to that value, and `chat_model` is `null` when the variable is unset or empty

### Requirement: Theme switch

Every page header SHALL hold a theme switch at its right: right of the scope
switcher in a chat, right of the page action on other pages. It SHALL toggle
between light and dark. With no stored theme, the theme SHALL follow the OS
colour scheme, including when it changes while the app is open. A toggle to the
theme the OS already shows SHALL remove the stored theme; a toggle to the other
theme SHALL store it per browser in `localStorage`. The stored theme SHALL be
applied before the page first draws. The switch SHALL stay on the first row of
the header at narrow widths. Below 640 px, a chat header SHALL be one row:
the title (truncated), the scope switcher as an icon button keeping its
accessible name, and the theme switch.

#### Scenario: Follows the OS by default

- **GIVEN** no stored theme and an OS set to dark
- **WHEN** the app loads
- **THEN** the dark theme shows and the switch is on

#### Scenario: Follows an OS change

- **GIVEN** no stored theme and the app open
- **WHEN** the OS colour scheme changes
- **THEN** the theme changes with it and the switch follows

#### Scenario: Toggle away from the OS and remember it

- **GIVEN** no stored theme and an OS set to light
- **WHEN** the person activates the switch
- **THEN** the dark theme shows, `dark` is stored, an OS change no longer moves the theme, and after a reload the dark theme shows

#### Scenario: Toggle back to the OS

- **GIVEN** a stored `dark` and an OS set to light
- **WHEN** the person activates the switch
- **THEN** the light theme shows, the stored theme is removed, and the theme follows the OS again

#### Scenario: No flash on load

- **GIVEN** a stored `light` and an OS set to dark
- **WHEN** the page loads
- **THEN** the light theme applies before first paint, set by an inline script in `index.html`

#### Scenario: Storage blocked

- **GIVEN** `localStorage` throws on access
- **WHEN** the app loads and the person activates the switch
- **THEN** the theme follows the OS on load, the switch still changes the theme for the session, an OS change does not move a theme the person chose, and nothing errors

#### Scenario: Name, state and keyboard

- **GIVEN** any page header
- **WHEN** a screen reader or the keyboard reaches the switch
- **THEN** it is a switch named "Dark theme" that reads on when the theme is dark, a tooltip describes the action without replacing the name, and Space and Enter toggle it

#### Scenario: Reduced motion

- **GIVEN** the OS asks for reduced motion
- **WHEN** the theme is toggled
- **THEN** the knob moves without a slide

#### Scenario: Narrow chat header

- **GIVEN** a chat with a long title in a window 360 px wide
- **WHEN** the header renders
- **THEN** it is one row of title, scope switcher as an icon button and theme switch; the title truncates; the icon and the switch stay on the first row; and the switcher keeps its name "Search scope: …" and opens the same menu

#### Scenario: Pages with a page action

- **GIVEN** a page with a page action, below 640 px
- **WHEN** the header renders
- **THEN** it keeps its second row, unchanged by the chat header rule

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

### Requirement: Settings in the sidebar

The sidebar SHALL show a "Settings" item at the bottom, above the model card, linking to `/app/settings`, with the same keyboard and contrast rules as the other items.

#### Scenario: Open Settings

- **GIVEN** the sidebar
- **WHEN** the person activates "Settings"
- **THEN** the Settings page opens at `/app/settings` and the item is marked current
