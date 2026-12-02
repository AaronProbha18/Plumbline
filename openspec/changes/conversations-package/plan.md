## Task
3.1 ADR 0005: the chat/conversations boundary and the service allowlist; architecture overview module table. Also fix every reference to the deleted `conversations.py` and to `Recorder` in `deps.py`: `AGENTS.md` line 32; `docs/architecture/overview.md` lines 17 (diagram), 40, 46 (module table), 118, 156; `docs/guides/backend-development-guide.md` lines 132, 308-311 (line 311 also names `tests/test_conversations.py`, now `tests/test_conversations_record_turn.py`). Also describe the service allowlist where only `LEGACY_ROUTE_IMPORTS` is described today: `docs/guides/backend-development-guide.md` section 1.1 (line 41) and `docs/architecture/overview.md` line 40; name `LEGACY_SERVICE_IMPORTS` and its stale-entry rule. ADR 0005 has no known-gaps section (its Consequences list holds only OPEN QUESTIONs), so add a "Known gaps" section and record in it that "`psycopg` only inside `if TYPE_CHECKING:` in `service.py`" is not enforced by import scanning, and could be enforced later by a small AST check covering both services.

## Scope
Docs only, no code. Guides read: `docs/guides/backend-development-guide.md`, `docs/architecture/overview.md`, ADR 0005, `AGENTS.md` Layout, `docs/guides/docs-site.md` rules via the `mkdocs build --strict` check. Every line number below was re-read against the current tree (HEAD with 2.2 committed); the "before" text is verbatim. Wording only states what the code does now (verified against `service.py`, `deps.py`, `test_boundaries.py`); nothing about the future beyond what #95/#98/#109 are already named for in `design.md`.

Search for other claims that `LEGACY_ROUTE_IMPORTS` is the only allowlist: `grep -rn "LEGACY\|legacy"` over all `*.md` outside `openspec/changes` finds exactly two places, `overview.md:40` and `backend-development-guide.md:41`, both in this plan. `REVIEW.md` has no allowlist wording. No other doc names `Recorder`, `conversations.py` or `test_conversations.py` (grep of `docs/`, `AGENTS.md`, `README.md`, `REVIEW.md`).

### Edits (file:line, before -> after)

**ADR `docs/adr/0005-backend-feature-packages.md`** (line numbers current):

1. Lines 92-95, the `*Autocommit.*` paragraph.
   - Before: "Connections are autocommit, so each statement commits alone and services open no transactions yet. Once a service opens `conn.transaction()`, a caught `UniqueViolation` inside it aborts the transaction, so that first change must use a savepoint or check before inserting."
   - After: "Connections are autocommit, so each statement commits alone. `features/conversations/service.py` `record_turn` is the first service to open `conn.transaction()`: it creates or resolves the conversation, calls `feedback.record_answer` and touches the conversation in one transaction, with no database error caught inside it. A caught `UniqueViolation` inside a transaction aborts it, so a service that must catch one inside a transaction uses a savepoint or checks before inserting. `record_answer` currently opens its own transaction, which nests as a savepoint inside `record_turn`'s; #95 removes it so the service owns the commit."
2. New paragraph inserted before "**Errors are raised by services and mapped once.**" (current line 97):
   - "**Chat and conversations.** `features/conversations/` owns the `conversations` table and the write of a turn (`record_turn`, with a thin `Recorder` that binds the connection and model ids). `features/chat/` runs the graph and the SSE stream and calls only `features.conversations.service`, never its repo. Values reach the service as arguments (`chat_model`, `embedding_model`, `threshold`), not as `Settings`. Chat's own check for an unknown `conversation_id` stays in its route until #98 moves it."
3. Lines 117-119, `**Enforcement.**`, append after "introduces.":
   - "A service may import only its own repo, other features' services, `answering`, `ingest`, `core` and `psycopg`; a flat module it still needs is listed in `LEGACY_SERVICE_IMPORTS` in `tests/test_boundaries.py` (today `features/conversations/service.py` -> `plumbline.feedback`, #95), beside `LEGACY_ROUTE_IMPORTS` for routes. Both lists follow the same three rules: an unlisted import fails, a stale entry fails (so removing the import forces removing the entry), and every entry names `#<issue>`."
4. New final section after Consequences (after line 138, end of file):
   ```
   ## Known gaps

   - `service.py` may import `psycopg` "for type hints only" (table above), but
     `tests/test_boundaries.py` only checks that the import is allowed, not how it is
     used. Both services today use a plain `import psycopg` for annotations. Enforcing
     "`psycopg` only inside `if TYPE_CHECKING:`" would need a small AST check and a
     change to both services; not done yet.
   ```
   (No other gap is claimed.)

**`docs/architecture/overview.md`:**

5. Line 17 (diagram). Before: `  API --> CONV[conversations.py] --> DB`. After: `  API --> CONV[features/conversations: service -> repo] --> DB` (same style as line 19).
6. Line 40 (API route row). Before: "Providers (`get_conn`, `get_retriever`, ...), the model caches and the `Recorder` live in `api/deps.py`." After: "Providers (`get_conn`, `get_retriever`, `get_recorder`, ...) and the model caches live in `api/deps.py`." And before: "today's flat-module imports sit in its temporary `LEGACY_ROUTE_IMPORTS` allowlist, each entry naming the issue that removes it" After: "today's flat-module imports sit in its temporary `LEGACY_ROUTE_IMPORTS` allowlist, and a service's (today `features/conversations/service.py` -> `plumbline.feedback`) in `LEGACY_SERVICE_IMPORTS`; each entry names the issue that removes it, and an entry the file no longer needs fails the test".
7. Line 46 (module table). Before: "`backend/src/plumbline/conversations.py`, called by the `/conversations` routes and by `POST /chat` through the `Recorder` in `api/deps.py`". After: "`backend/src/plumbline/features/conversations/`: `routes.py` calls `service.py` (title rules, not-found and invalid-title errors, and `record_turn`, one transaction that creates or resolves the conversation, calls `feedback.record_answer` and touches the conversation), which calls `repo.py` (SQL). `POST /chat` records through the `Recorder` that `get_recorder` in `api/deps.py` builds".
8. Line 118. Before: "through the `Recorder` in `api/deps.py`. In one transaction it also" After: "through the `Recorder` (`features/conversations/service.py`) that `get_recorder` builds. In one transaction it also" (rest of the sentence unchanged; check the line wrap).
9. Line 156. Before: "Each route calls one function in `conversations.py`." After: "Each route calls one function in `features/conversations/service.py`."

**`docs/guides/backend-development-guide.md`:**

10. Line 41 (section 1.1). Before: "module not yet behind a service goes in `LEGACY_ROUTE_IMPORTS` in `tests/test_boundaries.py` with the `#<issue>` that removes it." After: same, plus " A service's own flat-module import goes in `LEGACY_SERVICE_IMPORTS` the same way, and `service.py` may import only its own repo, other features' services, `answering`, `ingest`, `core` and `psycopg`. A stale entry fails the test."
11. Line 132. Before: "recorded before it streams, by the `Recorder` that `get_recorder` returns:" After: "recorded before it streams, by the `Recorder` (`features/conversations/service.py`) that `get_recorder` returns:". (Lines 133-135 about the transaction stay true.)
12. Lines 308-311 (8.1a). Before: "The real `Recorder` is tested on real tables in `tests/test_conversations.py`;" After: "The real `Recorder` is tested without a database in `tests/test_conversations_service.py` and on real tables in `tests/test_conversations_record_turn.py`;" (the rest of line 311 unchanged).

**`AGENTS.md`:**

13. Line 32. Before: `    api/deps.py            dependency providers, model caches, Recorder`. After: `    api/deps.py            dependency providers, model caches` (the `Recorder` class no longer lives there; `get_recorder` is a provider).

## Not in scope
- Any code or test change; `tasks.md`/`design.md`/`proposal.md` wording; response models (#109); documenting `features/chat` internals (#98) beyond the boundary paragraph; the ADR Status or any Accepted decision (edits above only record what 2.1-2.2 built and add a Known gaps section).
- No ADR text claims `psycopg` enforcement the tests do not do.

## Files
| File | Change |
| --- | --- |
| `docs/adr/0005-backend-feature-packages.md` | edits 1-4 (autocommit/transaction, chat-conversations boundary, enforcement + service allowlist, Known gaps) |
| `docs/architecture/overview.md` | edits 5-9 |
| `docs/guides/backend-development-guide.md` | edits 10-12 |
| `AGENTS.md` | edit 13 |

## Tests
- Docs have no unit tests. Verification is mechanical:
  - `mkdocs build --strict` passes (no broken link).
  - `grep -rn "conversations\.py\|test_conversations\.py\|deps import.*Recorder\|\`Recorder\` in \`api/deps" AGENTS.md docs README.md REVIEW.md` returns nothing.
  - Each claim re-checked against the code: `record_turn` does the three steps in one `conn.transaction()` (`service.py`); `get_recorder` builds `service.Recorder` (`api/deps.py`); `LEGACY_SERVICE_IMPORTS` and the three tests exist (`tests/test_boundaries.py`); the chat route calls only `get_recorder` (`features/chat/routes.py`; the route also imports `build_graph` from `plumbline.graph`, a legacy entry for #98, so the ADR says "calls only `features.conversations.service`" about conversations, not all imports).

## Checks to run
- `pip install -r docs-requirements.txt` if missing, then from the repo root `mkdocs build --strict`
- the grep above
- from `backend/`: `uv run python -m pytest tests/test_boundaries.py -q` and `uv run ruff check .` (no code change; sanity only)
- `openspec validate --all`
- `git diff --stat` shows only the four doc files plus `tasks.md` and `plan.md`.

## Risks / Questions
- **Editing an Accepted ADR.** AGENTS.md workflow rule 5: an Accepted ADR is followed or superseded, never silently contradicted. The edits only record what #92 and #93 built (as #92 did for the anatomy section) and add a gap list, but the ADR names "business tech review" as its sign-off. Question: should this ADR edit go to that review, i.e. is the PR description enough? Recommendation: mention it in the PR body.
- **The boundary paragraph states a rule for #98's chat package** ("calls only `features.conversations.service`"). It comes from `design.md` (triage decision 1) and is not enforced yet: the chat route still calls through `get_recorder` and imports `plumbline.graph`. The wording says "calls only" as the rule; if you prefer, say "will call only" until #98. Recommendation: keep "calls only", since `features/chat/routes.py` imports no conversations module today.
- **Overview line 118 wording and line wrap** need a reflow of the following lines; I will keep the lines near the 70-80 column style used there.
- **Known gaps** uses a plain "both services use `import psycopg` for annotations" statement: verified for `collections/service.py` and `conversations/service.py` at execute time with a grep before writing. Marked UNVERIFIED until then.
- **Does not touch** `docs/architecture/overview.md` line 40's mention of ADR "temporary" wording beyond the sentence above, and the frontend docs (no references).

## Decisions (approved)
- ADR boundary wording is "Chat will call only features.conversations.service (enforced when #98 removes chat's legacy entry)", not "calls only". PR body mentions the Accepted-ADR edit. `psycopg` annotation-only claim verified by grep. Wrapping style kept.
