## 1. Repo and service

- [x] 1.1 `features/conversations/repo.py`: today's SQL, one function per query, dataclass rows. Covered by the existing Postgres-backed tests.
- [x] 1.2 `features/conversations/service.py`: title rules, `InvalidTitle`, `NotFound("Conversation not found")`, list/get/rename/delete. Unit tests with a fake `repo` and no Postgres.
- [x] 1.3 `record_turn` and the thin `Recorder` in the service, with today's transaction and the `record_answer` call; values passed in, not `Settings`. Unit tests: new vs resume, scope passed to `touch`, and a raising `record_answer` fake leaves `touch` uncalled and the transaction rolled back.

## 2. Wiring

- [x] 2.1 Routes call the service only (no `HTTPException`); `api/deps.get_recorder` builds the service's `Recorder` from `settings.llm` / `settings.embeddings`; remove `Recorder` and its `ponytail:` note from `deps.py`; delete `plumbline/conversations.py`; tests switch imports. Full suite and the OpenAPI fixture pass unchanged; API tests assert the 404 body text.
- [x] 2.2 `test_boundaries.py`: add a separate `LEGACY_SERVICE_IMPORTS` (`features/conversations/service.py` → `plumbline.feedback`, #95) under the same three rules, and enforce ADR 0005's per-file rules for `features/conversations/`. Show each failure once with a deliberate bad import.

## 3. Docs

- [x] 3.1 ADR 0005: the chat/conversations boundary and the service allowlist; architecture overview module table. Also fix every reference to the deleted `conversations.py` and to `Recorder` in `deps.py`: `AGENTS.md` line 32; `docs/architecture/overview.md` lines 17 (diagram), 40, 46 (module table), 118, 156; `docs/guides/backend-development-guide.md` lines 132, 308-311 (line 311 also names `tests/test_conversations.py`, now `tests/test_conversations_record_turn.py`). Also describe the service allowlist where only `LEGACY_ROUTE_IMPORTS` is described today: `docs/guides/backend-development-guide.md` section 1.1 (line 41) and `docs/architecture/overview.md` line 40; name `LEGACY_SERVICE_IMPORTS` and its stale-entry rule. ADR 0005 has no known-gaps section (its Consequences list holds only OPEN QUESTION entries), so add a "Known gaps" section and record in it that "`psycopg` only inside `if TYPE_CHECKING:` in `service.py`" is not enforced by import scanning, and could be enforced later by a small AST check covering both services.
