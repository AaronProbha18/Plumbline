## 1. Repo and service

- [x] 1.1 Rebase onto `main` after #94 (PR #117) merges; confirm `ensure_row` is in `features/unanswered/service.py` and the suite passes before any change. Grep `record_answer` outside tests, docs and openspec: stop if any production caller other than `record_turn` exists.
- [x] 1.2 `features/feedback/repo.py` (`insert_answer`, `upsert_feedback`, `list_feedback_rows`; SQL unchanged) and `schemas.py` (`FeedbackRequest`). Covered by the existing Postgres-backed tests.
- [x] 1.3 `features/feedback/service.py`: `record_answer` with no transaction, `save_feedback` in one transaction raising `NotFound("Answer not found")`, `export_candidates`; `ensure_row` through the unanswered service. Unit tests with fake `repo`, fake `ensure_row` and a fake connection, no Postgres: the cases in `design.md`.

## 2. Wiring

- [ ] 2.1 `features/feedback/cli.py` (`main` via `Settings.from_env().database_url`, `DEFAULT_OUT` via `parents[5]`); `pyproject.toml` entry point `plumbline.features.feedback.cli:main`; re-sync the editable install. Test: `DEFAULT_OUT` equals the repo's `evals/feedback/candidates.yaml`. `test_feedback_export.py` switches to `cli.main` and `service.export_candidates` and passes.
- [ ] 2.2 Routes call the service only (no `HTTPException`); `features/conversations/service.py` imports `record_answer` from `features.feedback.service`; delete `plumbline/feedback.py`; tests switch imports, plus only the three changes named in `design.md`. Full suite, the OpenAPI fixture and `test_conversations_record_turn.py::test_recorder_failure_leaves_no_conversation` pass.
- [ ] 2.3 `test_boundaries.py`: drop the feedback routes entry and the conversations service entry (both #95), add `feedback` to `FEATURE_PACKAGES`. Show each failure once with a deliberate bad import.

## 3. Docs

- [ ] 3.1 ADR 0005: rewrite the autocommit paragraph (`record_answer` opens no transaction; the caller owns it) and add `Amended: #95: record_answer opens no transaction.` under Status in the same edit; name `features/<name>/cli.py` as a composition root beside `api/app.py` and `evals/runner.py`. `docs/architecture/overview.md` lines 40, 46, 49, 117, 176, 217, 247-249; `docs/guides/backend-development-guide.md` line 138. Grep for any other `plumbline/feedback.py`, `plumbline.feedback` or `feedback:main` reference and fix it.
