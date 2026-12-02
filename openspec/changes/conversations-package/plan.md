## Task
1.1 `features/conversations/repo.py`: today's SQL, one function per query, dataclass rows. Covered by the existing Postgres-backed tests.

## Scope
- Create `features/conversations/repo.py` with plain SQL moved verbatim from `plumbline/conversations.py`, one function per query, taking a connection, no rules (no title trimming, no title cut, no `InvalidTitle`, no `NotFound`, no id generation). Frozen dataclass rows with internal ids, following `features/collections/repo.py`.
- Functions (SQL text unchanged):
  - `insert(conn, public_id, title) -> int` (the `INSERT ... RETURNING id`; the service will build the title and `new_public_id("conv")`).
  - `resolve(conn, public_id) -> int | None`.
  - `touch(conn, conv_id, scope)`.
  - `list_all(conn) -> list[ConversationSummary]` (`public_id, title, updated_at`, same ORDER BY).
  - `get(conn, public_id) -> ConversationRow | None` (`id, public_id, title, scope`).
  - `list_turns(conn, conv_id) -> list[TurnRow]` (the `answers` query, same ORDER BY).
  - `indexed_document_ids(conn, public_ids: list[str]) -> set[str]` (the `documents` query).
  - `update_title(conn, public_id, title) -> ConversationSummary | None` (the `UPDATE ... RETURNING`).
  - `delete(conn, public_id) -> bool` (`rowcount == 1`).
- Rows: `ConversationSummary(public_id, title, updated_at)` (list_all, update_title), `ConversationRow(id, public_id, title, scope)` (get), `TurnRow(public_id, question, answer, abstained, citations, scope)`. Shaping into the response dicts (`conversation_id`, `answer_id`, `isoformat()`, `indexed` flag) is left to the service in 1.2.
- Guides read: `docs/guides/backend-development-guide.md` (sections 1, 3, 8), `docs/adr/0005-backend-feature-packages.md`. No `docs/architecture/overview.md` change in this task (cross-module work is 2.x/3.1); no migration, so `datamodel/` is untouched.

## Not in scope
- `service.py`, `record_turn`, `Recorder` (1.2, 1.3).
- Deleting or editing `plumbline/conversations.py`, routes, `api/deps.py`, existing tests, `test_boundaries.py` (2.1, 2.2). The old module stays the live code path, so nothing outside the new file changes behaviour.
- Docs (3.1). Response models (#109).

## Files
| File | Change |
| --- | --- |
| `backend/src/plumbline/features/conversations/repo.py` | new: functions and dataclasses above; imports only `psycopg`, `json`, `dataclasses` |
| `backend/tests/test_conversations_repo.py` | new, `db` marker: a few direct repo calls (see Tests) |

## Tests
- The existing `tests/test_conversations.py` and `tests/test_conversations_api.py` still exercise the old module until 2.1, so on their own they do not cover the new file. Add `test_conversations_repo.py` (same `conn` fixture as `test_collections_repo.py`), kept small:
  - `insert` then `resolve` round-trips the internal id; unknown public id resolves to `None`.
  - `list_all` orders newest `updated_at` first (insert two, `touch` the first), `[]` when empty.
  - `get` returns the row incl. `scope` after `touch` with a scope; `None` for unknown; `list_turns` returns answers in `created_at, id` order with citations and scope; `indexed_document_ids` returns only documents that exist.
  - `update_title` returns the new row and bumps `updated_at`; `None` for unknown; `delete` returns True then False, and the conversation's answers survive with `conversation_id` NULL.
- These mirror the scenarios already asserted in `test_conversations.py`, so they prove the moved SQL gives the same results. No spec scenarios exist (specs skipped; archived with `--skip-specs`).
- `test_boundaries.py::test_feature_repo_imports_only_psycopg_and_core` already picks up the new `repo.py` and proves its imports.

## Checks to run
From `backend/` (Postgres up via `docker compose up -d db`):
- `uv run ruff check . && uv run ruff format --check .`
- `uv run python -m pytest tests/test_conversations_repo.py tests/test_boundaries.py -q` (Windows: `python -m pytest`, per AGENTS.md)
- `uv run python -m pytest -q` (full suite; unchanged behaviour, db tests skip if Postgres is down)

## Risks / Questions
- Row shape: the old `get` returned a dict assembled from three queries. Splitting it into `get`, `list_turns` and `indexed_document_ids` keeps "one function per query" and lets the service do the shaping, but it is a judgment call versus one `get` returning a nested dataclass. Chosen: three functions.
- Two row types. Option A: one dataclass, with `list_all`/`update_title` also selecting `id` and `scope` (SQL text changes slightly). Option B: `ConversationSummary` and `ConversationRow`, SQL verbatim. Plan uses B. Confirm.
- The new repo test duplicates scenarios in `test_conversations.py` until that file moves in 2.1/1.2. Accepted as the cost of proving 1.1 alone; say if you would rather skip it and rely on 2.1.
- `repo.insert` splits title-building (service) from insert; title cut at 80 chars is therefore tested in 1.2, not here.
- No unverified library behaviour: only psycopg calls already in use.
