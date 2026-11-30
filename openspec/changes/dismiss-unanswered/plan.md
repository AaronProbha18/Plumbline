## Task
1.1 Alembic revision `0004` creates `unanswered_questions` and backfills one row per normalised refused or thumbs-down question; add `datamodel/models/plumbline/domains/rag/tables/unanswered_questions.yaml` in the same task (ADR 0004). Test upgrade, backfill and downgrade.

## Scope
- Revision 0004 with the design.md DDL; backfill from answers/feedback using a copy of the `_KEY` expression; `uq_` ULID ids generated in Python inside the migration (copy of `new_public_id`; migrations must not import app code). Resolves the design's UNVERIFIED note: same format is only practical by copying the Python generator.
- Datamodel YAML. Guides read: backend guide s7-8, datamodel README drift section.

## Not in scope
- record_answer/save_feedback upserts (1.2), list/API changes.

## Files
| File | Change |
| --- | --- |
| backend/migrations/versions/0004_unanswered_questions.py | new |
| datamodel/models/plumbline/domains/rag/tables/unanswered_questions.yaml | new |
| backend/tests/test_migrations.py | upgrade, backfill, downgrade tests |

## Tests
- Checks reject bad reason / long note; unique key.
- Backfill at 0003 -> 0004: refused and thumbs-down questions differing in case/spacing give one row each; answered and thumbs-up excluded; ids start `uq_`.
- Downgrade to 0003 drops the table, re-upgrade works; base-downgrade test includes the table.

## Checks to run
- `uv run ruff check . && uv run ruff format --check .` and `uv run pytest tests/test_migrations.py` (backend)
- datamodel validate, ddl, drift against alembic head

## Risks / Questions
- none
