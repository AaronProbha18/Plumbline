# api-timestamps Specification

## Purpose

One timestamp format for API responses: UTC with a `Z` suffix. Raw `datetime` fields get it from Pydantic; quality's `run_at` is normalized from the stored eval summary text, and the eval runner writes `Z` itself. Introduced by the `one-timestamp-format` change (issue #130).

## Requirements

### Requirement: One timestamp format in API responses

Every timestamp in a JSON API response SHALL be UTC with a `Z` suffix. Normalizing a timestamp SHALL change only its suffix and, for a non-UTC offset, its UTC instant; fractional-second digits SHALL be kept as written, neither trimmed nor padded.

#### Scenario: Any timestamp field

- **GIVEN** any API response with a timestamp field (documents, unanswered, jobs, conversations, quality)
- **WHEN** it is serialized
- **THEN** it is UTC with a `Z` suffix, e.g. `2026-01-01T09:00:00Z`

#### Scenario: Conversation updated_at

- **GIVEN** saved conversations
- **WHEN** `GET /conversations` lists them
- **THEN** each `updated_at` ends in `Z`

#### Scenario: Fractional seconds kept

- **GIVEN** a timestamp with fractional seconds, e.g. `2026-01-01T09:00:00.123456+00:00`
- **WHEN** it is normalized
- **THEN** it becomes `2026-01-01T09:00:00.123456Z`

### Requirement: Quality run_at from a stored summary

`GET /quality` SHALL return `run_at` as the stored summary's `started_at` in UTC with `Z` when that text parses and carries a UTC offset. Otherwise it SHALL return the text exactly as stored. The summary file is a trust boundary: a bad timestamp SHALL NOT cause an error response.

#### Scenario: Old summary with an offset

- **GIVEN** a stored summary with `started_at` `2026-11-25T09:00:00+00:00`
- **WHEN** `GET /quality` reads it
- **THEN** `run_at` is `2026-11-25T09:00:00Z`

#### Scenario: Unparsable or naive timestamp

- **GIVEN** a stored summary whose `started_at` cannot be parsed, or has no UTC offset
- **WHEN** `GET /quality` reads it
- **THEN** the response is 200 and `run_at` is the text exactly as stored

### Requirement: New eval summaries use the same format

The eval runner SHALL write the summary's `started_at` as UTC with `Z`.

#### Scenario: New run

- **GIVEN** a new eval run
- **WHEN** the runner writes the summary
- **THEN** `started_at` ends in `Z`
