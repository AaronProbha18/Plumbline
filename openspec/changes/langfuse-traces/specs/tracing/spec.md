## ADDED Requirements

### Requirement: Tracing is off unless configured

Tracing SHALL be off when `PLUMBLINE_TRACE` is unset or `off`: nothing is exported, behaviour and output are unchanged, and OpenTelemetry is not imported. `PLUMBLINE_TRACE` SHALL accept only `off`, `metadata` and `full`; `full` SHALL only take effect when set explicitly. When it is not `off` and the endpoint or either key is missing, or the value is not one of the three, startup SHALL fail naming the setting without echoing a value.

#### Scenario: Off by default

- **GIVEN** `PLUMBLINE_TRACE` unset or `off`
- **WHEN** the app answers a question
- **THEN** nothing is exported, the answer is unchanged, and no OpenTelemetry module is imported

#### Scenario: Incomplete configuration

- **GIVEN** `PLUMBLINE_TRACE=metadata` and no endpoint, or a missing key, or `PLUMBLINE_TRACE=on`
- **WHEN** the app starts
- **THEN** it fails naming the setting, and the message contains no value

### Requirement: Chat-answer trace

With tracing on, each chat turn SHALL produce one trace with a root span and `embed`, `retrieve`, `decide` and `generate` spans carrying the attributes the design lists; a corrective retry SHALL be a separate `generate-retry` span with its own messages, tokens and latency. Model spans SHALL record the parameters actually sent, not only `temperature`. An `embed` span SHALL hold the vector's dimension and never the vector. A failing model call's span SHALL carry the error class and a sanitised message only.

#### Scenario: Spans of an answer

- **GIVEN** tracing on and a fake model
- **WHEN** a chat turn finishes
- **THEN** an in-memory exporter holds one trace with the root, `embed`, `retrieve`, `decide` and `generate` spans and their attributes

#### Scenario: Retry span

- **GIVEN** a generate call that retries
- **WHEN** the trace is read
- **THEN** the retry is a separate `generate-retry` span with its own messages, tokens and latency

#### Scenario: Parameters on the wire

- **GIVEN** a model call that sends `num_ctx` to Ollama
- **WHEN** its span is read
- **THEN** the recorded parameters include `num_ctx`

#### Scenario: No vector

- **GIVEN** an `embed` span
- **WHEN** it is read
- **THEN** it holds the dimension and no vector

#### Scenario: Error recorded safely

- **GIVEN** a failing model call
- **WHEN** its span is read
- **THEN** it has the error class and a sanitised message, with no path, traceback or library text

### Requirement: Content only at full

At `metadata` a span SHALL contain no message text, output, retrieved text or question; at `full` it SHALL contain them. The docs SHALL say `full` exports question and passage text.

#### Scenario: Metadata level

- **GIVEN** `PLUMBLINE_TRACE=metadata`
- **WHEN** any span is read
- **THEN** it has no message text, output, retrieved text or question text

#### Scenario: Full level

- **GIVEN** `PLUMBLINE_TRACE=full`
- **WHEN** the `generate` span is read
- **THEN** it has the messages and the output

### Requirement: No secrets and no effect on answers

No key, secret or `Authorization` value SHALL appear in any span, log line or exported attribute. Export SHALL use a bounded queue that drops spans when full; an unreachable or rejecting endpoint SHALL never fail or slow an answer and SHALL be logged once without secrets. The request sent to the model SHALL be identical with tracing on and off. No response model SHALL change.

#### Scenario: Key scan

- **GIVEN** fake keys in the environment
- **WHEN** spans, log lines and exported attributes are scanned
- **THEN** no key, secret or `Authorization` value appears

#### Scenario: Exporter down

- **GIVEN** the endpoint is unreachable, the key wrong, or the server rejects the export
- **WHEN** turns run
- **THEN** answers are unaffected and not slowed, and one log line reports the failure without secrets

#### Scenario: Wire identical

- **GIVEN** the same inputs
- **WHEN** a model call is made with tracing on and off
- **THEN** the request bodies are byte-identical

#### Scenario: Responses unchanged

- **GIVEN** the OpenAPI fixture and `test_response_bytes.py`
- **WHEN** they run
- **THEN** no response model changed

### Requirement: Tracing boundaries

`answering/` and features SHALL NOT import `infra` or `opentelemetry`; only `infra/tracing.py` SHALL import `opentelemetry`; only composition roots SHALL import `infra/tracing.py`. The four settings SHALL each have a row in the Configuration docs table.

#### Scenario: Boundary tests

- **GIVEN** `answering/` and `features/`
- **WHEN** the boundary tests run, with an evidence case for the `opentelemetry` rule
- **THEN** neither imports `infra` or `opentelemetry`, and only the allowed modules import the tracing implementation

#### Scenario: Settings documented

- **GIVEN** the Configuration docs table
- **WHEN** compared with `core/settings.py`
- **THEN** each of the four new variables has a row
