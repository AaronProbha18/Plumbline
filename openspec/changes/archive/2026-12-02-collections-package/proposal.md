Issue: #92

Follows ADR 0005, migration step 5 (first feature package; sets the pattern for #93 to #98).

## Why

`collections.py` mixes rules and raw SQL in each function, so its logic can only be tested against Postgres.

## What Changes

- `features/collections/` gets the four ADR 0005 files:
  - `repo.py`: plain SQL, one function per query, taking a connection and returning dataclasses with internal ids. It defines `DuplicateKey` and raises it only for a `UniqueViolation` on `collections_name_lower`; any other unique violation propagates unchanged.
  - `service.py`: the rules (name cleaning, not-found, duplicate), `InvalidName(InvalidInput, ValueError)` and `DuplicateName(Conflict, ValueError)`, raising `NotFound` with today's messages ("Collection not found" for the collection routes, "Not found" for membership routes).
  - `routes.py`: calls the service only; no `HTTPException`, no `plumbline.collections` import.
  - `schemas.py`: request models only (triage decision B: no response models in this PR; see the linked response-models issue).
- `plumbline/collections.py` is deleted with no re-export. `api/deps.py` and `features/documents/routes.py` call `features.collections.service`; the documents allowlist entry is renamed to that import, still owned by #96.
- `test_boundaries.py`: removes the #92 allowlist entry and checks ADR 0005's per-file rules for `features/collections/`, plus "no other feature imports this `repo.py`".
- Service unit tests swap the `repo` module for a fake (no Postgres); the existing Postgres-backed tests keep covering the SQL.
- ADR 0005: record the response-models exception (with its issue) and, after merge, an "anatomy of a feature package" section.
- Docs: architecture overview module table.

## Non-Goals

- Changing behaviour, URLs, responses, SQL results or the OpenAPI document; unifying the two 404 messages; adding transactions; other features.

## Capabilities

### New

- none

### Modified

- none (behaviour-preserving refactor; archived with `--skip-specs`)

## Risk

| Area | Yes/No | Note |
| --- | --- | --- |
| Answer quality (retrieval, ranking, chunking, embeddings, prompts, graph) | No | `resolve_scope` moves unchanged; the chat scope uses the same SQL. |
| Connector / ingestion | No | |
| Auth / document ACLs | No | |
| Public API or stream contract | No | Bodies, statuses and the OpenAPI fixture stay identical. |
| Persistence / migration | No | |
| New external dependency or service | No | |

## Impact

`backend/src/plumbline/features/collections/{routes,service,repo,schemas}.py`, removed `backend/src/plumbline/collections.py`, `api/deps.py`, `features/documents/routes.py`; backend tests (`test_boundaries.py`, new service unit tests, import paths); `docs/adr/0005-backend-feature-packages.md`, `docs/architecture/overview.md`.
