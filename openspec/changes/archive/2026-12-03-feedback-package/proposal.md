Issue: #95

Follows ADR 0005 ("Anatomy of a feature package", set by #92), migration step 5. Depends on #94 (PR #117): `ensure_row` must already live in `features/unanswered/service.py`; this branch rebases onto `main` after it merges.

## Why

`feedback.py` mixes rules and raw SQL in the same functions, so its logic can only be tested against Postgres. `record_answer` also opens its own transaction, which nests as a savepoint inside `conversations.service.record_turn`'s and hides who owns the commit.

## What Changes

- `features/feedback/` gets the four ADR 0005 files:
  - `repo.py`: today's SQL (`insert_answer`, `upsert_feedback` returning the row count, `list_feedback_rows` returning frozen rows). SQL text unchanged.
  - `service.py`: `record_answer` (the `ans_` id, the four-key citation copy, `ensure_row` only for an abstention) with **no transaction of its own**: the caller owns it; `save_feedback` inside its own `conn.transaction()` (`ensure_row` only on a found thumbs-down), raising `NotFound("Answer not found")`; `export_candidates` (the `answerable` mapping and supporting stems). It calls `features.unanswered.service.ensure_row`, never that feature's repo.
  - `routes.py`: calls the service only, no `HTTPException`.
  - `schemas.py`: `FeedbackRequest` with its validator.
- `features/feedback/cli.py`: `plumbline-feedback-export`. `main` takes the database URL from `Settings.from_env().database_url`, calls `service.export_candidates` and writes the YAML. `DEFAULT_OUT` still resolves to `evals/feedback/candidates.yaml`. The command name is unchanged; the `pyproject.toml` entry point moves to `plumbline.features.feedback.cli:main`, so an editable install must be re-synced.
- `plumbline/feedback.py` is deleted with no re-export.
- `test_boundaries.py`: the feedback routes entry and the conversations service entry (`plumbline.feedback`, #95) are removed; `feedback` joins `FEATURE_PACKAGES`. No rule for `cli.py` yet (#102).
- Docs: ADR 0005 (autocommit paragraph, an "Amended" line, `cli.py` as a composition root); architecture overview; backend development guide.

**Deviation from the issue's first acceptance criterion** ("test changes limited to import paths"): `save_feedback` now raises `NotFound` and returns `None`, so `test_feedback_export.py` line 43 (`assert save_feedback(...)`) becomes a plain call and `test_unanswered.py` line 249 (`assert not save_feedback(...)`) becomes `pytest.raises(NotFound)`. The fake `record_answer` in `test_conversations_service.py` (line 211) stops opening a transaction and its comment, now untrue, is fixed. `verification.md` maps each to its new form.

## Non-Goals

- Changing behaviour, URLs, responses or SQL results; response models (#109); other features; a boundary rule for `cli.py` (#102).

## Capabilities

### New

- none

### Modified

- none (behaviour-preserving refactor; archived with `--skip-specs`)

## Risk

| Area | Yes/No | Note |
| --- | --- | --- |
| Answer quality (retrieval, ranking, chunking, embeddings, prompts, graph) | No | The answer row is written with the same values. |
| Connector / ingestion | No | |
| Auth / document ACLs | No | |
| Public API or stream contract | No | Bodies, statuses and the OpenAPI fixture stay identical. The CLI name, flags and output are unchanged. |
| Persistence / migration | No | Same SQL. `record_answer` joins the caller's transaction instead of nesting a savepoint; `record_turn` is its only production caller and already opens one. |
| New external dependency or service | No | |

## Impact

`backend/src/plumbline/features/feedback/{routes,service,repo,schemas,cli}.py`, removed `backend/src/plumbline/feedback.py`, `features/conversations/service.py` (one import), `backend/pyproject.toml` (entry point); backend tests (`test_boundaries.py`, service unit tests, import paths, the three changes above); `docs/adr/0005-backend-feature-packages.md`, `docs/architecture/overview.md`, `docs/guides/backend-development-guide.md`.
