## Task
1.2 `features/conversations/service.py`: title rules, `InvalidTitle`, `NotFound("Conversation not found")`, list/get/rename/delete. Unit tests with a fake `repo` and no Postgres.

## Scope
- Create `features/conversations/service.py`, following `features/collections/service.py`: calls `repo.<fn>(conn, ...)` through the module (`from plumbline.features.conversations import repo`), `psycopg` only for type hints, no `fastapi`/`api`/`infra`.
- Title rules, moved from `plumbline/conversations.py`:
  - `TITLE_CUT = 80`, `TITLE_MAX = 200` (200 matches the DB `conversations_title_check`, hit in 1.1).
  - `class InvalidTitle(InvalidInput, ValueError)`, same message `title must be 1-200 characters`.
  - `_title_from_question(question) -> str`: collapse whitespace, cut at 80 with `"…"`. Pure and private; `record_turn` (1.3) is its only caller, so it is tested here and wired there.
  - `_clean(title)`: strip, 1-200 else `InvalidTitle` (as `collections._clean`).
- Public functions, signatures as in `design.md`, each mapping repo rows to public-id-only dicts with the exact keys and values of today:
  - `list_all(conn) -> list[dict]`: `{"conversation_id", "title", "updated_at": iso}`.
  - `get(conn, public_id) -> dict`: runs `repo.get`, `repo.list_turns`, `repo.indexed_document_ids` in sequence, then builds `{"conversation_id", "title", "scope", "turns": [{"answer_id", "question", "answer", "abstained", "scope", "citations": [{"document_id", "title", "locator", "indexed"}]}]}`. Raises `NotFound("Conversation not found")` when `repo.get` is `None`.
  - `rename(conn, public_id, title) -> dict`: `_clean` first (an invalid title never reaches the repo), then `repo.update_title`; `None` -> `NotFound`; returns `{"conversation_id", "title", "updated_at": iso}`.
  - `delete(conn, public_id) -> None`: `NotFound` when `repo.delete` is false.
- Constraints carried forward:
  - Internal `id` (from `ConversationRow.id` and the `conv_id` passed to `list_turns`) stays inside the service; no returned dict contains it.
  - Transaction finding from 1.1: old `get` ran its three queries as separate autocommit statements (`get_conn` uses `autocommit=True`). The service keeps that: no `conn.transaction()` in 1.2.
  - `indexed_document_ids` is called with `list(cited)` even when empty, as today.
- Guides read: `docs/guides/backend-development-guide.md` (sections 1, 3, 8), `docs/adr/0005-backend-feature-packages.md` (Anatomy of a feature package), `features/collections/service.py` and `tests/test_collections_service.py` as the pattern. No cross-module work, so `overview.md` untouched here.

## Not in scope
- `create`, `resolve`, `touch`, `record_turn`, `Recorder` (1.3); the `conversations` repo calls those need are already in `repo.py`.
- Routes, `deps.py`, deleting `plumbline/conversations.py`, test import switches (2.1); `test_boundaries.py` (2.2); docs (3.1).
- The old module keeps its own `InvalidTitle`. The two classes coexist until 2.1 deletes the old one.

## Files
| File | Change |
| --- | --- |
| `backend/src/plumbline/features/conversations/service.py` | new: `InvalidTitle`, title helpers, `list_all`, `get`, `rename`, `delete` |
| `backend/tests/test_conversations_service.py` | new: unit tests with a fake `repo` (no `db` marker) |

## Tests
Fake repo as in `test_collections_service.py` (`monkeypatch.setattr(service, "repo", fake)`, dummy `conn=None`); rows are real `repo` dataclasses.
- `InvalidTitle`: `""`, `"   "`, `"x" * 201` raise it (is `InvalidInput` and `ValueError`, message `title must be 1-200 characters`) and the fake records no call; `"x" * 200` passes; the title is stripped before `update_title`.
- `_title_from_question`: whitespace collapsed (`"  What  is\nthe refund window? "` -> `"What is the refund window?"`); exactly 80 characters uncut; 81 cut to 80 plus `"…"`.
- Timestamps: test rows use timezone-aware `datetime(..., tzinfo=timezone.utc)` (as Postgres `timestamptz` returns) and assert the exact ISO string with the `+00:00` offset, in `list_all` and `rename`.
- `assert issubclass(service.InvalidTitle, InvalidInput)` (same base as the old class, so #89's error map returns 422 for both).
- If `test_boundaries.py` flags `psycopg` in `service.py`, fix it with ADR 0005's type-hint rule (no allowlist entry).
- `list_all` maps rows to `conversation_id`/`title`/ISO `updated_at`; empty list stays `[]`.
- `get`: output has only public ids (assert no `id` key at any level and the conversation's internal id appears nowhere in the dict); `list_turns` is called with the row's internal id; turn and citation shaping as today; `indexed` is true only for ids in `indexed_document_ids`; empty turns still calls `indexed_document_ids([])`; call order is `get`, `list_turns`, `indexed_document_ids`; unknown -> `NotFound("Conversation not found")` and no later call.
- `rename` returns the public dict; unknown -> `NotFound` with the exact message. `delete` true -> `None`, false -> `NotFound`.
- Service tests cover rules only. The SQL and the response bodies stay covered by `test_conversations_repo.py` and the API tests (unchanged until 2.1).

## Checks to run
From `backend/` (Windows: `python -m pytest`, per AGENTS.md):
- `uv run ruff check . && uv run ruff format --check .`
- `uv run python -m pytest tests/test_conversations_service.py tests/test_boundaries.py -q`
- `uv run python -m pytest -q` (full suite, behaviour unchanged since nothing imports the new service yet)

## Risks / Questions
- `_title_from_question` is added here though nothing calls it until 1.3. The title rules are listed in this task's text, so it is tested here. Alternative: build it in 1.3. Plan keeps it here.
- `get` and `rename` read `repo` rows' `updated_at` as `datetime` and call `.isoformat()`, as today; the service tests build rows with real `datetime`s.
- The `ConversationRow.id` passes through the service into `list_turns` only. A reviewer should check the dict-has-no-id test covers it.
- `test_boundaries.py` already checks `service.py` files; ADR 0005 allows `psycopg` for hints, so expect no allowlist entry. Confirm in the run.
- No unverified library behaviour.
