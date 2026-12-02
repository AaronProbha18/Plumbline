## 1. Prerequisite

- [x] 1.1 Confirm #72 (PR #79) is merged and rebase on `main`. Re-grep for `new_public_id` callers and for request error classes (`class .*(Exception|ValueError)`); update `proposal.md` and `design.md` if #72 added any.

## 2. Core package

- [x] 2.1 Add `core/ids.py` (move `new_public_id` unchanged) and switch every caller (`collections`, `conversations`, `feedback`, `unanswered`, and `ingestion` itself; migration `0004` keeps its local copy), with no re-export from `ingestion.py`. Run the full backend suite; test edits are import paths only.
- [x] 2.2 Add `core/errors.py` and make each request error subclass its base while keeping its current base (`InvalidTitle`, `InvalidName`, `ReasonRequired` → `InvalidInput`; `DuplicateName` → `Conflict`; `UnsupportedFileType` → `Unsupported`). Add a test that each is an instance of its new base. Full suite passes with no status-code or body change.
- [x] 2.3 `test_boundaries.py`: `core/` modules import no `psycopg`, `fastapi`, `httpx` or other `plumbline` package; show the test fails on a deliberate bad import, then remove it.

## 3. Docs

- [x] 3.1 `docs/architecture/overview.md`: list `core/` (ids, errors) in the module table and boundary rules.
- [x] 3.2 `docs/guides/backend-development-guide.md` §3.1: say request errors subclass a `core.errors` base (review finding on #88).
