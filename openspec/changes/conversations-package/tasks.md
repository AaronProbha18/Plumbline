## 1. Repo and service

- [x] 1.1 `features/conversations/repo.py`: today's SQL, one function per query, dataclass rows. Covered by the existing Postgres-backed tests.
- [x] 1.2 `features/conversations/service.py`: title rules, `InvalidTitle`, `NotFound("Conversation not found")`, list/get/rename/delete. Unit tests with a fake `repo` and no Postgres.
- [ ] 1.3 `record_turn` and the thin `Recorder` in the service, with today's transaction and the `record_answer` call; values passed in, not `Settings`. Unit tests: new vs resume, scope passed to `touch`, and a raising `record_answer` fake leaves `touch` uncalled and the transaction rolled back.

## 2. Wiring

- [ ] 2.1 Routes call the service only (no `HTTPException`); `api/deps.get_recorder` builds the service's `Recorder` from `settings.llm` / `settings.embeddings`; remove `Recorder` and its `ponytail:` note from `deps.py`; delete `plumbline/conversations.py`; tests switch imports. Full suite and the OpenAPI fixture pass unchanged; API tests assert the 404 body text.
- [ ] 2.2 `test_boundaries.py`: drop the #93 routes allowlist entry, add a separate `LEGACY_SERVICE_IMPORTS` (`features/conversations/service.py` → `plumbline.feedback`, #95) under the same three rules, and enforce ADR 0005's per-file rules for `features/conversations/`. Show each failure once with a deliberate bad import.

## 3. Docs

- [ ] 3.1 ADR 0005: the chat/conversations boundary and the service allowlist; architecture overview module table.
