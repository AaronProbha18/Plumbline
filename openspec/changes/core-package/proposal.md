Issue: #88

Depends on: #72 (PR #79). Start after it merges; rebase first. Follows ADR 0005 (`docs/adr/0005-backend-feature-packages.md`), migration step 1.

## Why

`new_public_id` lives in `ingestion.py`, so four modules import ingestion only to make an id, and each module defines its own error classes with no shared base.

## What Changes

- New `backend/src/plumbline/core/` package that does no I/O and imports nothing else from `plumbline`:
  - `core/ids.py`: `new_public_id(prefix)`, moved out of `ingestion.py` with no re-export.
  - `core/errors.py`: `PlumblineError` and its subclasses `NotFound`, `Conflict`, `InvalidInput`, `Unsupported`.
- Existing errors subclass the matching base, keeping their current base class too, so every existing `except` still matches: `InvalidTitle`, `InvalidName`, `ReasonRequired` → `InvalidInput`; `DuplicateName` → `Conflict`; `UnsupportedFileType` → `Unsupported`.
- Every `new_public_id` caller imports from `plumbline.core.ids`: `collections.py`, `conversations.py`, `feedback.py`, `unanswered.py`, and `ingestion.py` itself (an import, not a re-export). Migration `0004_unanswered_questions.py` keeps its own local copy (migrations must not import app code) and is not changed.
- `test_boundaries.py` fails if a `core/` module imports `psycopg`, `fastapi` or another `plumbline` package.
- Docs: the architecture overview's module table lists `core/`.

## Non-Goals

- Changing how routes map errors to status codes (next issue).
- Moving feature code.
- `ParseError` (connector contract, unchanged per ADR 0005), `LegacyConfigError` and `JudgeNotValidated` (not request errors).

## Capabilities

### New

- none

### Modified

- none (behaviour-preserving refactor; archived with `--skip-specs`)

## Risk

| Area | Yes/No | Note |
| --- | --- | --- |
| Answer quality (retrieval, ranking, chunking, embeddings, prompts, graph) | No | |
| Connector / ingestion | No | `ingestion.py` loses `new_public_id`; ingestion behaviour is unchanged. |
| Auth / document ACLs | No | |
| Public API or stream contract | No | URLs, status codes and bodies unchanged; proven by the existing API tests. |
| Persistence / migration | No | No migration is touched; `0004` keeps its local copy of `new_public_id`. |
| New external dependency or service | No | |

## Impact

New `backend/src/plumbline/core/{__init__,ids,errors}.py`; `backend/src/plumbline/{ingestion,collections,conversations,feedback,unanswered}.py`; `backend/tests/test_boundaries.py` and import paths in tests; `docs/architecture/overview.md`.
