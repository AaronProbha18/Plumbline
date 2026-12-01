## MODIFIED Requirements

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
