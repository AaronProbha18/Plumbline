## MODIFIED Requirements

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
