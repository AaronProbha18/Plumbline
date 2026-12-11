## ADDED Requirements

### Requirement: Hosted providers from the table

OpenAI (chat and embeddings) and Anthropic (chat only) SHALL be supported through entries in the provider table, with no provider-specific code outside it. A provider without embedding models SHALL be refused for `PLUMBLINE_EMBEDDINGS` at startup with a message saying so. A provider outside the table SHALL be refused at startup with a message naming every supported provider.

#### Scenario: Hosted chat model answers

- **GIVEN** `PLUMBLINE_LLM=openai:<model>` (or `anthropic:<model>`) and its key set
- **WHEN** the app starts and a question is asked
- **THEN** startup accepts the provider and the answer comes from it through LiteLLM

#### Scenario: Anthropic embeddings refused

- **GIVEN** `PLUMBLINE_EMBEDDINGS=anthropic:<model>`
- **WHEN** the app starts
- **THEN** it fails with a message that Anthropic has no embedding models

#### Scenario: Unknown provider

- **GIVEN** a provider still outside the table
- **WHEN** the app starts
- **THEN** it fails naming the supported providers, including `openai` and `anthropic`

#### Scenario: Only the table changes

- **GIVEN** a new provider is added
- **WHEN** its change is reviewed
- **THEN** only the provider table, its settings docs and a smoke test change, and the no-provider-branch test passes

### Requirement: API keys never exposed

Provider keys SHALL be read from the environment through `Settings` and SHALL NOT appear in any log line, error message or API response; messages name the variable only.

#### Scenario: Key not echoed

- **GIVEN** a sentinel value in `OPENAI_API_KEY`
- **WHEN** the app starts, the health endpoint is read, and a model call fails with that key
- **THEN** the sentinel appears in no captured log line, error message or response

### Requirement: What leaves the machine is stated

When a chat or embedding model is hosted, startup SHALL log one line per hosted role naming the provider and what it receives; the health endpoint SHALL say which roles are hosted and by which provider; and the welcome screen and the Documents upload hint SHALL name the provider and what is sent instead of saying documents stay on the machine. `privacy.md` and `your-data.md` SHALL say what leaves and to whom.

#### Scenario: Hosted chat model

- **GIVEN** a hosted chat model and local embeddings
- **WHEN** the app starts and the welcome screen opens
- **THEN** one log line says questions and retrieved passages are sent to the provider, and the welcome screen says the same, naming it

#### Scenario: Hosted embeddings

- **GIVEN** a hosted embedding model
- **WHEN** the app starts and the Documents page opens
- **THEN** one log line and the upload hint say every document chunk is sent to the provider

#### Scenario: All local

- **GIVEN** Ollama for both models
- **WHEN** the welcome screen opens
- **THEN** it says documents stay on the machine, and no hosted line is logged

### Requirement: Opt-in smoke tests

Each supported hosted provider SHALL have a smoke test making one short real call. Without its key it SHALL be skipped with a reason naming the variable.

#### Scenario: Key not set

- **GIVEN** the provider's key is not set
- **WHEN** the smoke tests run
- **THEN** that provider's test is skipped with a reason naming the variable

### Requirement: Provider documentation

Each supported provider SHALL have a section in `model-providers.md` with its id format, key variable name, what is sent to it, and that it is not measured against the 0.80 gate. The docs SHALL say that switching to an embedding model of another dimension is refused (409) and needs a migration and a re-embed. The documented models SHALL be in LiteLLM's bundled price map.

#### Scenario: Provider section

- **GIVEN** the docs
- **WHEN** read
- **THEN** each supported provider has a section with its id format, key variable name, a privacy note and "not measured against the 0.80 gate"

#### Scenario: Price map covers documented models

- **GIVEN** the documented hosted models
- **WHEN** the unit tests run
- **THEN** each is found in the bundled price map
