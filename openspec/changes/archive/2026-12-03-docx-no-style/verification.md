## Checks Run

Run in this session, on `fix/126-docx-no-style` at `387eaa1` (Postgres container `plumbline-db-1` healthy).

| Command | Result |
| --- | --- |
| `openspec validate docx-no-style` | valid |
| `uv run ruff check .` (backend/) | All checks passed |
| `uv run ruff format --check .` (backend/) | 143 files already formatted |
| `uv run python -m pytest -q -rs` (backend/, Postgres up) | 575 passed, 1 skipped (`test_models.py:67`, needs Ollama) |
| Both new tests against the pre-fix `docx.py` (`git show c71e178:...`) | 2 failed: `AttributeError: 'NoneType' object has no attribute 'name'` (`docx.py:46`, no default style); `... no attribute 'rpartition'` (`_heading_level`, unnamed style). They pass with the fix. |
| `grep -n "\.style" backend/src/plumbline/connectors/builtin/docx.py` | one hit: `28:    style = block.style`, inside `_style_name`. No other `.style` access (tables and cells read only `.text`). |
| Golden corpus parse, before vs after (`corpus_cap.py compare`, capture taken before the fix) | see below |
| `npm run lint` (frontend/) | oxlint ran, no errors reported |
| `npm run build` (frontend/) | built in 1.63s |
| `npm test` (frontend/) | **FAIL: 55 of 55 test files fail to load, "no tests"** (`TypeError: Cannot read properties of undefined (reading 'config')`, `Vitest failed to find the current suite/runner`). Same result after a clean `npm ci`. See Deviations. |

Not run: `datamodel` checks (no `db-change`, no Alembic revision) and `mkdocs build --strict` (no `docs/` change).

Golden corpus output:

```
employee-handbook.docx title: Lumen Ridge Outfitters Employee Handbook sections: 10 identical
meeting-notes-2026-q3.docx title: Leadership Meeting Notes, Q3 2026 sections: 6 identical
returns-policy.docx title: Lumen Ridge Outfitters Returns Policy sections: 6 identical
trail-ebike-manual.docx title: Lumen Ridge Trail E-Bike Owner Manual sections: 7 identical
ALL IDENTICAL: 4 files
```

## Scenario Coverage

| Spec scenario | Test |
| --- | --- |
| PDF is indexed | existing tests, unchanged (full backend suite green) |
| DOCX is indexed | existing `tests/test_docx_connector.py` and `tests/test_conformance.py`, unchanged |
| DOCX without a default or named paragraph style | `test_paragraph_without_default_style_is_body_text` (no default style) and `test_paragraph_with_unnamed_style_is_body_text` (unnamed style), both in `tests/test_docx_connector.py`. Each asserts its setup edit took effect. They exercise `DocxConnector.parse`; no HTTP-level upload test was added (design.md specifies only these two). |

## Eval Results

N/A per eval-plan. The golden-corpus before/after comparison above replaces a full eval run: 4 files, title, sections and locators identical.

## Deviations

- Design and specs: none. The diff is `_style_name` plus its 3 call sites in `docx.py`, the two tests, and `tasks.md`.
- Frontend `npm test` cannot load any test file in this environment. The branch changes no frontend file (`git diff origin/main...HEAD -- frontend` is empty), so this is not caused by the change. The cause is not diagnosed (vitest 5.1.0 matches `package.json`; Node v24.22.3). It is recorded as a failed check, not skipped.

- Reported by the reviewer: clean `main` (`067dd42`) passes all 55 test files (464 tests) after `npm ci` on Node 22.23.5. Node 24 could not be tried there (download blocked). CI (`.github/workflows/ci.yml`) runs `npm test` in `frontend/` on Node 24, so CI is the deciding check. Merge condition: the CI frontend job is green on this PR. If it fails the same way, it is a Node 24/vitest problem affecting every PR; open a separate issue.

- Update: CI on PR #132 ran green, including the frontend job (`npm test`, Node 24). The local failure was this machine, not the change.

## Verdict

FAIL (as run locally; see the CI update above). The frontend test run is a failed check (55/55 files fail to load). The backend checks and the change's own evidence all pass. This is an environment problem outside the diff; the verdict stands until the frontend suite runs green here or you tell me to accept it.
