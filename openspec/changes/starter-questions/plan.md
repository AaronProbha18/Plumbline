## Task
1.1 Alembic 0009: `starter_questions` (`document_id` and `chunk_id` FKs `ON DELETE CASCADE`, `question` with a length CHECK, `created_at`) and `starter_question_runs` (`document_id` PK, FK `ON DELETE CASCADE`, `processed_at`, `generated`, `kept`); `jobs_kind_check` gains `starter_questions`. Same task: the two new YAML tables (with the cascading FKs) and `jobs.yaml` in `datamodel/models/plumbline/domains/rag/tables/` (ADR 0004), and `JobKind` in `features/jobs/schemas.py`. Tests: migration up and down; #131's drift test passes with the new kind; deleting a document through SQL (`DELETE FROM documents`, no application code) leaves no rows in either `starter_questions` or `starter_question_runs`.

## Scope
- Guides read: `docs/guides/backend-development-guide.md` (sections 7, 8), `datamodel/README.md` ("Plumbline's model and the drift rule").
- New revision `0009_starter_questions.py` (plain SQL via `op.execute`, like 0006 and 0008). Never edit 0008 (guide 7.2): the kind CHECK is replaced with `ALTER TABLE jobs DROP CONSTRAINT jobs_kind_check, ADD CONSTRAINT jobs_kind_check CHECK (kind IN ('recheck_all', 'starter_questions'))`. Downgrade restores the one-kind CHECK.
- `starter_questions`: `id bigserial PK`, `document_id` and `chunk_id` (FKs `ON DELETE CASCADE`), `question text NOT NULL CHECK (char_length(question) BETWEEN 1 AND 300)`, `created_at timestamptz NOT NULL DEFAULT now()`, index on `document_id` (serving groups by document).
- `starter_question_runs`: `id bigserial PK`, `document_id bigint NOT NULL UNIQUE` (FK cascade), `processed_at timestamptz NOT NULL DEFAULT now()`, `generated int NOT NULL`, `kept int NOT NULL`.
- YAML: `starter_questions.yaml`, `starter_question_runs.yaml` (`system_columns: [created_at]` / `[]` with `processed_at` as an explicit column), `jobs.yaml` check and descriptions.
- `JobKind = Literal["recheck_all", "starter_questions"]`.

## Not in scope
- Any service, repo, handler, route or submit code (tasks 2.x, 3.x).
- Registering a handler for the new kind: nothing submits it yet.
- Docs (4.1).

## Files
| File | Change |
| --- | --- |
| `backend/migrations/versions/0009_starter_questions.py` | new: two tables, index, kind CHECK swap, downgrade |
| `datamodel/models/plumbline/domains/rag/tables/starter_questions.yaml` | new |
| `datamodel/models/plumbline/domains/rag/tables/starter_question_runs.yaml` | new |
| `datamodel/models/plumbline/domains/rag/tables/jobs.yaml` | `jobs_kind_check` expr and `kind` description |
| `backend/src/plumbline/features/jobs/schemas.py` | `JobKind` gains `starter_questions` |
| `backend/tests/test_migrations.py` | up/down and cascade tests |
| `datamodel/tests/test_plumbline_model.py` | expected columns of the two new tables (found at execute) |
| `backend/tests/fixtures/openapi.json` | regenerated: `JobResponse.kind` const becomes an enum (found at execute) |

## Tests
- Spec "Kinds in step": the existing `test_closed_sets.test_check_matches_the_set` (`jobs`, `kind`) goes red when only `JobKind` changes and green with the migration; no new test needed.
- `test_migrations.py` (db): 0009 creates both tables and downgrade to 0008 removes them and leaves `jobs` working with `recheck_all` only (a `starter_questions` insert fails before, succeeds after upgrade); the existing `test_downgrade_removes_tables` still passes.
- `test_migrations.py` (db): insert a document, chunk, question and run row; `DELETE FROM documents` through SQL leaves zero rows in both tables. Also: question length CHECK rejects `''` and 301 characters; a second run row for one document is rejected.
- Drift (#131): run `datamodel/tools/drift.py` between an Alembic-head database and the DDL generated from the YAML; no differences.
- Red first: write the new migration tests and the `JobKind` change, see them fail, then add the revision.

## Checks to run
- `cd backend && uv run ruff check . && uv run ruff format --check . && uv run pytest tests/test_migrations.py tests/test_closed_sets.py tests/test_jobs_api.py -q -rs` (needs `docker compose up -d db`; db tests skip otherwise, which is not a pass)
- `cd datamodel && make validate test`
- `cd datamodel && PLUMBLINE_EMBEDDING_DIM=8 make ddl`, then `drift.py` on the two databases per `datamodel/README.md`; record the output.
- `cd backend && uv run pytest -q`

## Risks / Questions
- The task text says `starter_question_runs` has `document_id` as PK. The YAML model always injects a `bigserial id` PK (`tools/model.py`), so a `document_id` PK would drift. Plan: `id` PK plus `document_id UNIQUE`, as `document_collections` does. Same guarantee (one run row per document); design.md's wording is loose, not changed.
- Question length bound (300) is not in the design; a plan choice. Confirm or give a number.
- Drift CI is not a required check; I can only run it locally if Postgres with pgvector is up. If it can't run, `verification.md` says so rather than claiming a pass.
