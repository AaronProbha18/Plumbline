## Task
2.2 `test_boundaries.py`: add a separate `LEGACY_SERVICE_IMPORTS` (`features/conversations/service.py` → `plumbline.feedback`, #95) under the same three rules, and enforce ADR 0005's per-file rules for `features/conversations/`. Show each failure once with a deliberate bad import.

## Scope
Guides read: `docs/guides/backend-development-guide.md` (1.1, 1.3, 8), ADR 0005 (the Feature files table and Enforcement), `tests/test_boundaries.py` as it stands.

How enforcement works today (what this task mirrors):
- Routes: `LEGACY_ROUTE_IMPORTS` plus three tests: (1) every routes file's plumbline/psycopg imports must be within `{own service, own schemas, api.deps}` plus its allowlist entry; (2) an allowlist entry whose module the file no longer imports fails (stale), and so does a file that does not exist; (3) each entry names `#<number>`.
- Per-feature files: `FEATURE_PACKAGES = ["collections"]` drives three tests: service imports no `fastapi`/`plumbline.api`/`plumbline.infra`; repo imports only `plumbline.core*` (plus psycopg); schemas import no `psycopg` or `*.repo`. `test_no_feature_imports_another_features_repo` already scans every feature file.
- Gap found: nothing yet limits what a service may import beyond the three forbidden prefixes. `service.py` can import `plumbline.feedback` today without any test noticing, so an allowlist for it would have nothing to bite on. This task adds the missing "unlisted import" check for services; that is the first of the "three rules" for `LEGACY_SERVICE_IMPORTS`.

Changes, all in `backend/tests/test_boundaries.py`:
1. `FEATURE_PACKAGES = ["collections", "conversations"]`. The three existing per-file tests then run for conversations' service, repo and schemas. (Routes are already covered for every feature.)
2. New `LEGACY_SERVICE_IMPORTS = {"features/conversations/service.py": {("plumbline.feedback", "#95")}}`, with a comment like the routes one (until a feature's dependency is behind a service, each entry names the issue that removes it), separate from `LEGACY_ROUTE_IMPORTS` so each layer's exception is visible.
3. Three new tests mirroring the routes ones, reusing `_internal_imports`:
   - `test_feature_service_imports_only_what_adr_0005_allows`: for each `FEATURE_PACKAGES` feature, `_internal_imports(service.py)` minus the allowed set minus the feature's legacy modules must be empty. Allowed (ADR 0005 service row): `psycopg`; `plumbline.core*`; `plumbline.features.<feature>.repo`; `plumbline.features.<other>.service`; `plumbline.answering*`; `plumbline.ingest*` (the last two do not exist yet, allowed by the ADR so later moves need no edit here).
   - `test_legacy_service_imports_have_no_stale_entry`: each key must be an existing service file (`FEATURE_PACKAGES` features), and each listed module must still be imported by it. This is the property you asked for: when #95 moves `record_answer` and the import disappears, this test fails until the entry is deleted.
   - `test_legacy_service_imports_name_an_issue`: each entry's issue matches `#\d+`.
- Confirmed by reading the existing service: `collections/service.py` imports only `core.*` and its own repo, and `conversations/service.py` imports `psycopg`, `core.errors`, `core.ids`, its own repo and `plumbline.feedback`, so both pass the new rule with the one entry above.

## Not in scope
- Production code; docs and ADR text (3.1); `routes.py` rules (unchanged, already general); the `LEGACY_ROUTE_IMPORTS` tests (not refactored or parametrised, only mirrored).
- Enforcing "`psycopg` in a service is for type hints only" (ADR wording; not testable by import scanning, same as for collections). Flagged below.
- Other features' `FEATURE_PACKAGES` entries (their own issues add them).

## Files
| File | Change |
| --- | --- |
| `backend/tests/test_boundaries.py` | `FEATURE_PACKAGES` + `"conversations"`; new `LEGACY_SERVICE_IMPORTS`; three new tests |

## Tests
The tests are the change. Proof they bite ("show each failure once"): each case below is run once with a temporary bad edit to a conversations file, the failing `test_boundaries.py` output captured, and the edit reverted (`git diff` on the conversations package shows nothing afterwards). Nothing from this is committed.

| # | Temporary edit | Expected failing test |
| --- | --- | --- |
| 1 | `service.py`: `import fastapi` | `test_feature_service_imports_no_http_api_or_infra` (message names `conversations/service.py`) |
| 2 | `service.py`: `from plumbline import retrieval` | `test_feature_service_imports_only_what_adr_0005_allows` |
| 3 | `service.py`: `from plumbline.features.collections import repo` | `test_no_feature_imports_another_features_repo` (and the allowed-set test) |
| 4 | `service.py`: remove the `record_answer` import line (temporarily) | `test_legacy_service_imports_have_no_stale_entry` |
| 5 | `LEGACY_SERVICE_IMPORTS` entry with issue `"TBD"` | `test_legacy_service_imports_name_an_issue` |
| 6 | `repo.py`: `from plumbline import feedback` | `test_feature_repo_imports_only_psycopg_and_core` |
| 7 | `schemas.py`: `import psycopg` | `test_feature_schemas_import_no_sql_or_repo` |
| 8 | `routes.py`: `from plumbline.features.conversations import repo` | `test_routes_import_only_what_adr_0005_allows` |

Where it is recorded: not as committed test code (a test that deliberately fails cannot live in the suite, and a parametrised "bad file in a tmp dir" harness would be extra machinery for one-off proof). The transcript (case, edit, failing test, message) goes in this task's execute report and is copied into `verification.md` by `rag-verify` as evidence, with the full suite green on the clean tree as the final line.

## Checks to run
From `backend/` (Windows: `python -m pytest`):
- `uv run ruff check . && uv run ruff format --check .`
- `uv run python -m pytest tests/test_boundaries.py -q` (clean tree: all pass)
- The 8 deliberate-failure runs above, one at a time, each reverted before the next; then `git status` shows only `tests/test_boundaries.py` (and `tasks.md`/`plan.md`) changed.
- `uv run python -m pytest -q` (full suite)

## Risks / Questions
- **The service "unlisted import" rule is new, not just an entry.** Without it `LEGACY_SERVICE_IMPORTS` is decorative. It also applies to `collections/service.py` (passes today). Question: is adding this rule inside 2.2 acceptable? I think it is required by "under the same three rules", and it makes ADR 0005's service row enforceable. The alternative is only the staleness and issue-number tests, which cannot fail for an import nobody checks.
- **Allowed set is wider than today's code needs** (`answering`, `ingest`, other features' `service`), straight from the ADR table; those packages are not created yet. Keeps later migrations from editing this rule.
- **Type-hint-only `psycopg` is unenforced** (same as collections). Accepted.
- **Evidence step edits production files temporarily** (cases 1-8) and reverts them; no commit in between. If you would rather not touch tracked files, I can do the same in a scratch copy of the package, at the cost of copying `src/` and pointing `PKG` at it. Recommendation: temporary edits plus a clean `git diff` check.
- **Docs for the service allowlist** are in 3.1 (ADR note). The backend guide 1.1 and `overview.md` line 40 currently describe only `LEGACY_ROUTE_IMPORTS`; 3.1's wording ("the service allowlist") could be widened to name them. Suggest adding them to 3.1 when it is planned.
- No unverified library behaviour: only `ast` helpers already in the file.

## Decisions (approved)
- All four questions approved. Evidence reverts: after each case the edited file is restored (`git checkout`, or a byte-compared copy for `test_boundaries.py`) and `git diff`/`git status --porcelain` compared to the pre-case baseline. The `psycopg` type-hint rule stays unenforced and is recorded as a known gap in task 3.1. 3.1 widened to guide 1.1 and overview line 40.
