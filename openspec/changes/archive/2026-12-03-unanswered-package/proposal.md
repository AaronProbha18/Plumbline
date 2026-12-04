Issue: #94

Follows ADR 0005 ("Anatomy of a feature package", set by #92), migration step 5. Depends on #93 (PR #111): this branch rebases onto `main` after it merges.

## Why

`unanswered.py` mixes rules and raw SQL in the same functions, and its routes raise `HTTPException` and catch every exception themselves, so the feature's rules can only be tested against Postgres.

## What Changes

- `features/unanswered/` gets the four ADR 0005 files:
  - `repo.py`: today's SQL, one function per query (`list_rows`, `find_key`, `latest_is_refusal`, `set_dismissed`, `clear_dismissed`, `find_open_key`, `latest_question`, `mark_rechecked`, `mark_resolved`, `ensure_row`), frozen dataclass rows. SQL text unchanged.
  - `service.py`: the open/dismissed split, counts and `LIMIT`; the `days` rule (`InvalidDays(InvalidInput)`, text `days must be 7, 30 or 90`); the reason rule (`ReasonRequired(InvalidInput)`, same base); `NotFound("Not found")` for dismiss, restore and re-check; re-check through `build_graph` with the retriever, LLM and threshold passed in as values; `ensure_row` as a pass-through for `feedback.py`.
  - `routes.py`: calls the service only, no `try`, no `HTTPException`.
  - `schemas.py`: `DismissRequest` (responses stay dicts until #109).
- `core/errors.py` gains `Unavailable(PlumblineError)`, mapped to 503 in `api/errors.py`. The service catches `Exception` (not `BaseException`) around re-check's lookup and graph call, logs it with the stack trace, and raises `Unavailable("Re-check failed")`; `NotFound` is raised outside the `try`.
- The service reaches the graph through `plumbline.graph` under a `LEGACY_SERVICE_IMPORTS` entry owned by #99, which moves it to `answering/`.
- `feedback.py` imports `ensure_row` from `features.unanswered.service`; it is called inside `feedback.py`'s transactions and opens none of its own.
- `plumbline/unanswered.py` is deleted with no re-export.
- Docs: ADR 0005 gets `Unavailable` in the error map and a note that feature repos may read other features' tables in read-only joins; the architecture overview drops `unanswered.py`.

**Deviation from the issue's first acceptance criterion** ("test changes limited to import paths"): because dismiss and restore now raise `NotFound` and return `None`, six assertions in `tests/test_unanswered.py` change shape: two `assert not dismiss/restore(...)` become `pytest.raises(NotFound)`, four `assert dismiss/restore(...)` become plain calls. `verification.md` maps each old test to its new form. No other assertion changes.

## Non-Goals

- Changing behaviour, URLs, responses or SQL results; response models (#109); the `answering` package (#99); moving `feedback.py` (#95); making dismiss's read-then-update atomic; other features.

## Capabilities

### New

- none

### Modified

- none (behaviour-preserving refactor; archived with `--skip-specs`)

## Risk

| Area | Yes/No | Note |
| --- | --- | --- |
| Answer quality (retrieval, ranking, chunking, embeddings, prompts, graph) | No | Re-check calls the same graph with the same retriever, LLM and threshold. |
| Connector / ingestion | No | |
| Auth / document ACLs | No | |
| Public API or stream contract | No | Bodies, statuses (422, 404, 503) and the OpenAPI fixture stay identical. |
| Persistence / migration | No | Same SQL, no new transactions. |
| New external dependency or service | No | |

## Impact

`backend/src/plumbline/features/unanswered/{routes,service,repo,schemas}.py`, removed `backend/src/plumbline/unanswered.py`, `core/errors.py`, `api/errors.py`, `feedback.py` (one import); backend tests (`test_boundaries.py`, service unit tests, `test_unanswered.py`, `test_core_errors.py` imports); `docs/adr/0005-backend-feature-packages.md`, `docs/architecture/overview.md`.
