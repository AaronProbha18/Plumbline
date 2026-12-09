## Checks Run

Run at commit 2732069 on `chore/189-index-foreign-keys`. Postgres is `pgvector/pgvector:pg18` on port 5435 (shell-only `POSTGRES_PORT`; 5432 and 5434 belong to other worktrees).

| Command | Result |
| --- | --- |
| `cd backend && DATABASE_URL=...:5435/plumbline uv run python -m pytest -q -rs` | 833 passed, 1 skipped (`tests/test_models.py:67` needs Ollama on localhost:11434) |
| `uv run ruff check .` | All checks passed |
| `uv run ruff format --check .` | 166 files already formatted |
| `npm ci` in `frontend/`, then `uvx pre-commit run --all-files` | All 13 hooks passed (none failed or skipped), including oxlint |
| `openspec validate index-foreign-keys` | Change 'index-foreign-keys' is valid |
| Drift check (db-change), run by hand: create `alembic` and `generated` databases; `PLUMBLINE_EMBEDDING_DIM=8 alembic upgrade head` into `alembic` (ran 0009 -> 0010; both new indexes present in `pg_indexes`); `validate.py` (11 tables, 0 errors) and `ddl.py`; load `schema.sql` into `generated` (11 tables); `drift.py <alembic> <generated>` | `no drift`, exit 0 |

Notes on the drift run:
- No `make` or `psql` on this Windows host, so the CI steps were run by hand; `drift.py`'s `psql` calls were redirected to `docker exec` in the db container by a wrapper kept outside the repo.
- A first attempt was invalid and is not counted: `alembic upgrade head` failed for lack of `PLUMBLINE_EMBEDDING_DIM`, and the `generated` load was skipped because `psql -c` ignores stdin. Both were fixed and the whole sequence re-run from fresh databases.
- The `plumbline-drift` job in `datamodel.yml` re-runs this on the PR.
- The `test_foreign_key_indexes_exist_at_head_and_roundtrip` test compares `pg_index` / `pg_class` / `pg_attribute` structure (table, columns, name), not `indexdef` text.

## Scenario Coverage

| Spec scenario | Test |
| --- | --- |
| N/A: the change has no `specs/` delta (no behaviour change). Task 1.1's own test requirement is covered by the row below. | `backend/tests/test_migrations.py::test_foreign_key_indexes_exist_at_head_and_roundtrip` (both indexes by name, table and column at head; absent after downgrade to 0009; present after upgrade to head) |

## Eval Results

N/A per eval-plan (no read or write path changes). Its pass rule, backend suite plus the drift check, is met locally; the `plumbline-drift` CI job is not yet run.

## Deviations

None from design.md or the proposal. The test asserts catalog structure rather than `indexdef` text, as approved; the `starter_questions` note went in the table `description` because the table has no notes field.

## Verdict

PASS
