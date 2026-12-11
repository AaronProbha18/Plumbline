## ADDED Requirements

### Requirement: Retrieved chunk count is a setting

Every answering path (chat, the Unanswered re-check, the starter-question check and the eval runner) SHALL retrieve and send at most `PLUMBLINE_TOP_K` chunks. `PLUMBLINE_TOP_K` SHALL be an integer from 1 to 20, default 5 until the eval in this change decides otherwise. The upper bound keeps the retrieved chunks inside the chat model's context length: 20 chunks of at most 1,000 characters fit the 8,192-token context the baseline models run with. Any other value SHALL stop the app and the eval runner at startup with a message naming the variable and the allowed range, without echoing the value. The eval summary SHALL record the `top_k` used.

#### Scenario: Default used and recorded

- **GIVEN** `PLUMBLINE_TOP_K` unset
- **WHEN** the app answers, and when the eval runs
- **THEN** both use the default, and the eval summary records it as `top_k`

#### Scenario: Setting applied

- **GIVEN** `PLUMBLINE_TOP_K=3`
- **WHEN** a question is answered in chat, re-checked from Unanswered, or asked by the eval
- **THEN** at most 3 chunks are retrieved and sent to the model

#### Scenario: Invalid value refused

- **GIVEN** `PLUMBLINE_TOP_K` set to `0`, `-1`, `21` or `abc`
- **WHEN** the app or the eval runner starts
- **THEN** it fails with "PLUMBLINE_TOP_K must be an integer from 1 to 20", and the message does not contain the value
