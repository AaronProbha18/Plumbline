## Checks Run

All run in this session from `D:\PROJECTS\plumbline-218` on branch `feat/218-stored-cited-passages` (real Postgres, `pgvector/pgvector:pg18` compose container).

| Command | Result |
| --- | --- |
| `uv run ruff check .` (backend) | All checks passed |
| `uv run ruff format --check .` (backend) | 168 files already formatted |
| `uv run python -m pytest -n auto -q` (backend) | 899 passed, 1 skipped |
| `npm run lint` (frontend) | no findings |
| `npm run build` (frontend) | built; only the existing chunk-size notice |
| `npm test` (frontend, from `D:\`) | 63 files, 516 tests passed |
| `openspec validate store-cited-passages` | valid |
| `openspec validate --all` | 27 passed, 0 failed |
| `mkdocs build --strict` (docs venv) | built, exit 0 |
| `tools/validate.py --model models/plumbline` (datamodel) | 1 domains, 11 tables, 0 errors |
| `python -m pytest -q -rs tests` (datamodel, Postgres via `docker exec` psql shim, `DATAMODEL_TEST_DATABASE_URL` set) | 51 passed, 0 skipped |
| Drift: `alembic upgrade head` -> `drift_a`; `ddl.py` (`PLUMBLINE_EMBEDDING_DIM=8`) + `CREATE EXTENSION vector` -> `drift_b`; `tools/drift.py` | `no drift`, exit 0 (psql run through `docker exec` shim; throwaway DBs dropped). Run locally in this session. The `plumbline-drift` CI job also runs on the PR; it is not a required check, so look for it green there too. |

Not run: `make` (not installed; same commands run directly). Browser check: see below. No eval: see Eval Results.

## Scenario Coverage

| Spec scenario | Test |
| --- | --- |
| saved-conversations: Saved answer keeps passages | `backend/tests/test_feedback_service.py::test_record_answer_copies_citation_keys_and_serialises_scope`; `backend/tests/test_feedback.py` (stored row holds `id` and `text`) |
| saved-conversations: Restored citation expands | `backend/tests/test_conversations_api.py::test_restored_citation_carries_its_saved_passage`; `frontend/src/chat/Citations.test.tsx` "expands a restored citation that kept its passage, like a live one" |
| saved-conversations: Answer saved before passages were kept | `backend/tests/test_conversations_api.py::test_answer_saved_before_passages_were_kept_returns_neither`; `frontend/src/chat/Citations.test.tsx` "shows a restored citation saved without a passage as a plain row..." |
| saved-conversations: Cited document deleted | `backend/tests/test_conversations_api.py::test_deleted_source_is_marked_and_the_answer_stays`; `frontend/src/chat/Citations.test.tsx` "notes a source that is no longer indexed..." |
| document-management: Delete an indexed document | `backend/tests/test_documents_api.py::test_delete_document_204_removes_document_and_chunks` |
| document-management: Delete clears quoted passages | `backend/tests/test_documents_repo.py::test_clear_saved_passages_drops_only_that_documents_text_and_keeps_order` (Postgres); `test_documents_api.py::test_delete_clears_the_documents_passages_from_saved_answers`; `test_documents_service.py::test_delete_clears_passages_then_deletes_in_one_transaction` |
| document-management: Unknown or already-deleted id | `backend/tests/test_documents_api.py::test_delete_unknown_and_repeat_404`; `test_documents_service.py::test_delete_not_found_when_nothing_was_deleted` |

No uncovered scenario. Tests were written first for task 2.1 only; for 1.1, 1.2 and 3.1 code and tests were written together.

## Eval Results

N/A per eval-plan (retrieval, prompts and the model are unchanged).

## Deviations

- Restore returns `id` and `text` as `null`, not absent, for answers saved before this change (design.md and proposal.md updated; reason: response bytes follow the model's field order).
- The design's UNVERIFIED SQL needed `%(doc)s::text` (`AmbiguousParameter` on Postgres); fixed and recorded in design.md.
- Files outside the task list, same reason (docs move with code): `backend/tests/fixtures/openapi.json`, `docs/guides/frontend-development-guide.md`, `docs/architecture/overview.md`, fixtures in five existing backend tests, and the no-internal-ids check in `test_conversations_api.py` (accepts `c<n>` only for a citation's own `id`).
- Commit `fc94a8d` (task 1.1) is not green on its own; its fixture landed in the next commit. The PR is squash-merged.
- No GIN index on `answers.citations` (design: only if delete gets slow).

## Manual browser check

Checked by the owner in a browser on 2026-12-10, in both themes (light and dark), against the demo conversation:

1. Turn 1's card expands with the passage: pass.
2. Turn 2 (saved before this change) shows the plain "Demo Handbook - p. 2" row: pass.
3. After deleting the cited document and reloading, Turn 1 says "Source no longer indexed" and keeps its title and location: pass.

## Verdict

PASS. Every command above ran locally in this session, including drift and `mkdocs build --strict`, and the owner's browser check passed. The CI `plumbline-drift` job also runs on the PR.
