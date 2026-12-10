## MODIFIED Requirements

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
