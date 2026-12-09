## Checks Run

Run this session in the `plumbline-182` worktree, Postgres on port 5436 (`DATABASE_URL` set in the shell).

| Command | Result |
| --- | --- |
| `uv run python -m pytest -q -rs` (backend/) | 833 passed, 1 skipped before the merge of `main`; 848 passed, 1 skipped after it (Ollama-only `test_models.py:67`). Includes `test_openapi_contract.py`, `test_response_bytes.py`, `test_boundaries.py`, `test_boundaries_evidence.py`. |
| `uv run ruff check . ../scripts` | All checks passed |
| `uv run ruff format --check . ../scripts` | 172 files already formatted |
| `openspec validate root-modules-into-infra` | valid |
| `mkdocs build --strict` | built, no warnings |
| `python scripts/check_links.py` | links ok (442 files) |
| `npm ci` (frontend/), then `uvx pre-commit run --all-files` (re-run after the merge) | all hooks passed, including oxlint (no frontend file changed) |
| grep of the merged tree for `plumbline.models`, `plumbline.model_status`, `plumbline.db`, `from plumbline import db`, `db.database_url`, bare `models.py`/`model_status.py`/`db.py` | only intentional hits: synthetic evidence-case entries, the proposal, the ADR 0005 amendment and its kept original sentence |
| Drift check, eval | Not applicable: no `db-change`, no `answer-quality-change`, no Alembic revision. |

The first full-suite run in this session had 1 failure (`ChatOllama` import) because I ran it with `--active`, which picked up the wrong virtualenv (`datamodel/.venv`). Re-run against the project environment: 833 passed. `datamodel/.venv` in the main checkout was restored with `uv sync --locked`.

## Confirms

- No specs in this tier, so there are no scenarios to map. The proposal's claims are covered by tests: the `GET /models/chat/status` bytes and the spy on `model_status.chat_status` by `test_response_bytes.py`; the frozen OpenAPI fixture by `test_openapi_contract.py`; the new package-root rules by `test_package_root_holds_only_init_py` and `test_package_root_directories_are_the_adr_0005_set`; `stray-root-file` and the new `stray-root-package` fail naming the stray in `test_boundaries_evidence.py`.
- The deleted `route-entry-removed` evidence case went through `test_routes_import_only_what_adr_0005_allows`, the same assertion the `routes-*` cases (`routes-psycopg`, `routes-own-repo`, `routes-connectors`) still cover, so deleting it loses no branch. `route-entry-stale` now uses a synthetic entry, like the service case.
- `models.py`, `model_status.py` and `db.py` no longer exist at the package root; no shims.

## Deviation

- `AGENTS.md` Layout block edited (outside the change's listed files) because it named the removed root modules; approved.
- `test_boundaries_evidence.py` net +1 test (832 → 833).
- `plan.md` is committed with the change, as in earlier changes.

Verdict: PASS
