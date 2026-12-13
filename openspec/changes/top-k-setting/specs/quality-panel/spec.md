## MODIFIED Requirements

### Requirement: Configuration mismatch warning

When the evaluated chat model, embedding model, abstain threshold or `top_k` differs
from the running configuration, the cards SHALL say the result is not
current. A summary without `top_k` SHALL count as `top_k` 5, the only value used before it was a setting.

#### Scenario: Different configuration

- **GIVEN** a summary made with a different model or threshold than the app runs
- **WHEN** the Connectors page opens
- **THEN** the cards say the result is not current

#### Scenario: Different top_k

- **GIVEN** a summary with `top_k` 5 and the app running with `PLUMBLINE_TOP_K=3`
- **WHEN** the Connectors page opens
- **THEN** the cards say the result is not current, naming "retrieved chunks"

#### Scenario: Summary without top_k

- **GIVEN** a summary with no `top_k` field and the app running with `top_k` 5
- **WHEN** `GET /quality` reads it
- **THEN** `top_k` is not among `config_differences`
