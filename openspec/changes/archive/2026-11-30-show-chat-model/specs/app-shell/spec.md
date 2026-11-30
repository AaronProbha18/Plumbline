## ADDED Requirements

### Requirement: Running chat model in the sidebar footer

`GET /health` SHALL return `chat_model`: the backend's configured chat model id, or `null` when none is configured. The sidebar footer SHALL show that id when it is present. The footer SHALL present it as a card above the Docs link, labelled Model with a Configured status that means only that a model id is set, not that the model answers. When it is `null`, or `/health` fails, the footer SHALL show nothing in its place and no error.

#### Scenario: Footer shows the configured model

- **GIVEN** the backend runs with a chat model configured
- **WHEN** the app loads
- **THEN** the sidebar footer shows that model's name

#### Scenario: Model shown as configured

- **GIVEN** a chat model is configured
- **WHEN** the app loads
- **THEN** the footer card above Docs is labelled Model and marked Configured

#### Scenario: No model name available

- **GIVEN** no model name is available, because none is configured or `/health` fails
- **WHEN** the app loads
- **THEN** the footer shows nothing in its place and no error

#### Scenario: Health reports the model

- **GIVEN** `PLUMBLINE_LLM` is set
- **WHEN** a client calls `GET /health`
- **THEN** the response is `status: "ok"` with `chat_model` equal to that value, and `chat_model` is `null` when the variable is unset or empty
