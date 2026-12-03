Issue: #97

Follows ADR 0005 ("Anatomy of a feature package", set by #92), migration step 5. Depends on #96 (PR #120): this branch rebases onto `main` after it merges.

## Why

`/quality` and `/connectors` sit in a routes file that calls the flat `quality.py` and builds the connector listing inline, under two route allowlist entries owned by #97.

**Corrected premise.** The issue says quality "mixes HTTP, rules and raw SQL". It has no SQL and no database: `quality.py` reads the eval runner's summary JSON and allowlists fields from it, and is already tested without Postgres. So the feature has no `repo.py`, and the fourth acceptance criterion ("unit-tested with a fake repo") is rewritten as **"the service's rules run without Postgres"**.

## What Changes

- `features/quality/` gets three files:
  - `service.py`: `load_quality(path, running)` with `GATED`, `COUNTS`, `EVAL_COMMAND`, `NOT_MEASURED`, moved unchanged (the file read stays here: it is the trust boundary); `list_connectors(connectors: dict[str, Any]) -> list[dict]` (sorted by name; `name`, `extensions` as a list, `contract_version`, `builtin`). `builtin` is a whole-segment match of `type(c).__module__` against `plumbline.connectors.builtin` (`m == p or m.startswith(p + ".")`).
  - `routes.py`: calls the service only; passes `settings.eval_summary` and the running `llm`, `embeddings`, threshold as today; the connectors dependency is annotated `dict[str, Any]`, so no `plumbline.connectors` import.
  - `schemas.py`: a one-line docstring, no models (both routes are bodiless `GET`s; responses stay dicts until #109).
  - No `repo.py`.
- `plumbline/quality.py` is deleted with no re-export.
- `test_boundaries.py`: remove the two quality route entries (#97); add `quality` to `FEATURE_PACKAGES`; the repo rule applies when `repo.py` exists, and **a feature without `repo.py` may not import `psycopg` in its service at all**, not even for type hints.
- ADR 0005 anatomy: "A feature with no SQL has no `repo.py`; file reads at a trust boundary stay in the service." Plus the no-`psycopg` rule.
- Docs: architecture overview and backend guide references to `quality.py`.

## Non-Goals

- Changing behaviour, URLs, responses or the summary allowlist; response models (#109); other features.

## Capabilities

### New

- none

### Modified

- none (behaviour-preserving refactor; archived with `--skip-specs`)

## Risk

| Area | Yes/No | Note |
| --- | --- | --- |
| Answer quality (retrieval, ranking, chunking, embeddings, prompts, graph) | No | `/quality` reports a past eval run; nothing that answers changes. |
| Connector / ingestion | No | `/connectors` lists the same loaded connectors. The builtin check becomes a whole-segment match; both built-in connectors live in submodules of `plumbline.connectors.builtin` (its `__init__.py` defines none), so every current result is the same. |
| Auth / document ACLs | No | |
| Public API or stream contract | No | Bodies, statuses and the OpenAPI fixture stay identical. |
| Persistence / migration | No | No database access. |
| New external dependency or service | No | |

## Impact

`backend/src/plumbline/features/quality/{routes,service,schemas}.py`, removed `backend/src/plumbline/quality.py`; backend tests (`test_boundaries.py`, `test_quality.py` import, new `test_quality_service.py`); `docs/adr/0005-backend-feature-packages.md`, `docs/architecture/overview.md`, `docs/guides/backend-development-guide.md`.
