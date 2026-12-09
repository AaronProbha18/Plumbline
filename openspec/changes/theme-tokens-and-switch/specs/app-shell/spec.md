## ADDED Requirements

### Requirement: Theme switch

The sidebar footer SHALL hold a theme control next to Docs that cycles
system -> light -> dark. The choice SHALL be stored per browser in
`localStorage`, with system as the default and the fallback when storage is
missing or blocked. System SHALL follow the OS colour scheme, including when
it changes while the app is open. The stored choice SHALL be applied before
the page first draws.

#### Scenario: Default is system

- **GIVEN** no stored theme and an OS set to dark
- **WHEN** the app loads
- **THEN** the dark theme shows and the control reads System

#### Scenario: Cycle and remember

- **GIVEN** the theme is System
- **WHEN** the person activates the theme control twice
- **THEN** the theme is Light then Dark, Dark is stored, and after a reload the dark theme shows

#### Scenario: No flash on load

- **GIVEN** a stored choice of Light and an OS set to dark
- **WHEN** the page loads
- **THEN** the light theme applies before first paint, set by an inline script in `index.html`

#### Scenario: Storage blocked

- **GIVEN** `localStorage` throws on access
- **WHEN** the app loads and the person activates the control
- **THEN** the theme follows the OS on load, the control still changes the theme for the session, and nothing errors
