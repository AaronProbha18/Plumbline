# model-status Specification

## Purpose

Telling the app whether the configured chat model can answer: a read-only endpoint reports `active` or `unavailable` with a fixed reason, cached for 30 seconds, so the sidebar can show it without slowing `GET /health`. Introduced by the `model-status` change (issue #82).

## Requirements

### Requirement: Chat model status endpoint

`GET /models/chat/status` SHALL report whether the configured chat model is reachable and present: `active`, or `unavailable` with a short fixed reason. It SHALL NOT expose URLs, keys or internal details. It SHALL cache the result for 30 seconds, and `refresh=true` SHALL bypass the cache. `GET /health` SHALL NOT call the model.

#### Scenario: Provider unreachable

- **GIVEN** the model provider is stopped or unreachable
- **WHEN** the status is requested
- **THEN** it is `unavailable` with a short reason, and no URL, key or internal detail

#### Scenario: Model not present

- **GIVEN** a configured model name that the provider does not have
- **WHEN** the check runs
- **THEN** the status is `unavailable`

#### Scenario: Cached

- **GIVEN** repeated page loads within the cache period
- **WHEN** the status is requested
- **THEN** the model is checked at most once

#### Scenario: Health stays fast

- **GIVEN** `GET /health`
- **WHEN** the model is down
- **THEN** it still answers quickly, so container health checks are unaffected
