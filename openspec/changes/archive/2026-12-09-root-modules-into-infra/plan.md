## Task
3.1 Update `docs/architecture/overview.md` (model-status row, migration note), backend guide §6 and §7.4, and add the dated ADR 0005 amendment line. `mkdocs build --strict`, `check_links.py`, typos; full suite, ruff, pre-commit; `verification.md`.

## Scope
- overview: the diagram node `models.py`, the model-status row (path, `api/deps.get_chat_status`), the package-root rule (replaces the "temporary allowlist" note).
- backend guide §6.1, §6.4 code label, §7.4 (`Settings.from_env().database_url`).
- ADR 0005: one dated `Amended:` line; the original `plumbline/db.py ... converges with it later` sentence stays.
- `AGENTS.md` Layout block lists `models.py` and `db.py` at the package root, which is now false (AGENTS.md rule 7: docs describe what the code does): fix those two lines.
- Checks: mkdocs build --strict, `check_links.py`, typos, full suite, ruff, pre-commit.
## Not in scope
- `verification.md`: written by the orchestrator's rag-verify run, not this loop.
- Any code.

## Files
| File | Change |
| --- | --- |
| `docs/architecture/overview.md` | as in Scope |
| `docs/guides/backend-development-guide.md` | §6.1, §6.4, §7.4 |
| `docs/adr/0005-backend-feature-packages.md` | amendment line |
| `AGENTS.md` | Layout block |

## Tests
- `mkdocs build --strict` and `check_links.py` (links resolve), typos, `test_settings_docs.py` in the suite.

## Checks to run
- `mkdocs build --strict`; `python scripts/check_links.py` (UNVERIFIED invocation, read the script); `uvx pre-commit run --files <changed>`; full backend suite; ruff.

## Risks / Questions
- none
