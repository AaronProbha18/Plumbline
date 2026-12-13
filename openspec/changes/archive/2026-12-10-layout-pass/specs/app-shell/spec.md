## MODIFIED Requirements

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
