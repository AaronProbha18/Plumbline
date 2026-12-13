# model-calls Specification

## Purpose

Every chat, judge, sweep, status and embedding call goes through one LiteLLM adapter that translates `provider:model` ids from a single provider table, pins its request parameters, and keeps its dependency safe. Introduced by the `litellm-model-calls` change (issue #112).

## Requirements

### Requirement: One LiteLLM adapter
Every model call SHALL go through `infra/models.py`, the only module that imports `litellm`, keeping today's interfaces for callers.

#### Scenario: Boundary
- **GIVEN** the backend package
- **WHEN** searched
- **THEN** only `infra/models.py` imports `litellm`, and nothing imports `langchain.chat_models`, `langchain.embeddings` or `langchain_ollama`

#### Scenario: Same shape to callers
- **GIVEN** a chat answer (including the retry's message list), a judge verdict, a starter-question sweep call and a model status check
- **WHEN** each runs against Ollama
- **THEN** it goes through LiteLLM and returns the same shape to its caller as today, plus usage

#### Scenario: No network on import
- **GIVEN** the app imports its modules
- **WHEN** no model call has been made
- **THEN** no network request leaves the process

### Requirement: Ids translated in the adapter
Model ids SHALL keep the `provider:model` form outside the adapter. The adapter SHALL split on the first colon and map the provider per call kind; providers outside the map SHALL be rejected at startup, naming the supported set.

#### Scenario: Translation
- **GIVEN** configured ids in `provider:model` form
- **WHEN** the adapter calls LiteLLM
- **THEN** `ollama:llama3.1:8b` (chat) becomes `ollama_chat/llama3.1:8b`, and `ollama:nomic-embed-text:latest` (embedding) becomes `ollama/nomic-embed-text:latest`, shown by a unit test

#### Scenario: No provider branches
- **GIVEN** `infra/models.py`
- **WHEN** the no-provider-branches test runs
- **THEN** provider names appear only in the `PROVIDERS` table, and no code compares the provider name; prefixes, provider-specific parameters, required environment variables and the default `api_base` all come from the table

#### Scenario: Unknown provider
- **GIVEN** an unmapped provider (for example `google_genai:…`)
- **WHEN** the app or the eval runner starts
- **THEN** it fails with "unknown provider google_genai; supported: ollama"

### Requirement: Pinned request behaviour
Every chat and judge call SHALL set `temperature` and the context length explicitly at today's effective values, and LiteLLM SHALL use the bundled price map.

#### Scenario: Explicit parameters
- **GIVEN** a chat or judge call
- **WHEN** the adapter sends it
- **THEN** `temperature` and the context length are set explicitly, with a test asserting the values

#### Scenario: Bundled price map
- **GIVEN** the app, the eval runner and the Docker image
- **WHEN** LiteLLM computes a cost
- **THEN** it uses the bundled price map (`LITELLM_LOCAL_MODEL_COST_MAP=True`), shown by a test

### Requirement: Dependency safety
`litellm-core` SHALL be pinned exactly with hashes, compromised releases SHALL fail CI, and new releases SHALL wait at least 7 days.

#### Scenario: Pin
- **GIVEN** `uv.lock`
- **WHEN** read
- **THEN** `litellm-core` is pinned to 1.112.0 with hashes, and `litellm` (full) is not installed

#### Scenario: Compromised release
- **GIVEN** a lock file in which 1.82.7, 1.82.8 or 1.107.0 resolves
- **WHEN** CI runs
- **THEN** the check fails and names the version

#### Scenario: Cooldown
- **GIVEN** a dependency release published less than 7 days ago
- **WHEN** the lock file is updated
- **THEN** it is not picked up (`exclude-newer = "7 days"`)

### Requirement: Answers unchanged
Embeddings and answers SHALL match the LangChain path within measured noise.

#### Scenario: Embedding parity
- **GIVEN** every chunk of the sample corpus embedded before and after this change
- **WHEN** the vectors are compared
- **THEN** each pair has cosine similarity of at least 0.9999, or the change stops for the re-index decision

#### Scenario: Eval
- **GIVEN** the full eval with the baseline models and threshold 0.3
- **WHEN** it runs
- **THEN** no metric regresses beyond its tolerance in `eval-plan.md`, with results in `verification.md`
