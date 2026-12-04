## Context

On `main` after #96: `features/quality/routes.py` calls `plumbline/quality.py` (`load_quality`) and imports `FileConnector` from `plumbline.connectors` for a type hint, under two route allowlist entries owned by #97. `GET /connectors` builds its listing inline, marking a connector builtin when `type(c).__module__.startswith("plumbline.connectors.builtin.")`. `quality.py` reads a JSON file; there is no SQL. `test_boundaries.py` applies the repo rule to every feature in `FEATURE_PACKAGES` and reads `repo.py` unconditionally; whole-package matching is `_in()` (#95).

## Decisions

### No `repo.py` (triage decision 1)

- **Choice**: `features/quality/` has `routes.py`, `service.py`, `schemas.py`. ADR 0005's anatomy gains: "A feature with no SQL has no `repo.py`; file reads at a trust boundary stay in the service."
- **Rejected**: the file read in `repo.py` (stretches "plain SQL, takes a connection"); an empty `repo.py` (a file with no purpose).

### Fourth criterion rewritten (triage decision 2)

- "GIVEN the service's rules WHEN unit-tested THEN they run without Postgres." `test_quality.py` already exercises `load_quality` from fixture files; `test_quality_service.py` covers `list_connectors` with fake connector objects.

### Boundary tests without a repo (triage decision 3)

- `test_feature_repo_imports_only_psycopg_and_core` skips a feature whose `repo.py` does not exist.
- New rule, closing the back door: for a feature with no `repo.py`, `service.py` imports no `psycopg` at all (any `psycopg` module, including under `if TYPE_CHECKING:`; `_internal_imports` walks the whole tree, so a guarded import is still seen). Shown once by adding `import psycopg` to `features/quality/service.py`.
- Remove `("plumbline.connectors", "#97")` and `("plumbline.quality", "#97")` from `LEGACY_ROUTE_IMPORTS`; add `quality` to `FEATURE_PACKAGES`. Each failure shown once.

### `GET /connectors` (triage decision 4)

- `service.list_connectors(connectors: dict[str, Any]) -> list[dict]`: sorted by `name`; `extensions` as a list; `builtin` is `m == p or m.startswith(p + ".")` with `m = type(c).__module__`, `p = "plumbline.connectors.builtin"`.
- **Same results today**: `plumbline/connectors/builtin/__init__.py` is empty; `PdfConnector` and `DocxConnector` live in `builtin.pdf` and `builtin.docx` (entry points in `pyproject.toml`), so both stay builtin and every third-party connector stays not builtin.
- The route annotates `dict[str, Any]` (as #96 does) and drops the `plumbline.connectors` import.

### `load_quality` (triage decision 5)

- Moved unchanged with its constants into `service.py`; same signature. The route passes `settings.eval_summary` and `{"llm": settings.llm or "", "embeddings": settings.embeddings or "", "threshold": settings.abstain_threshold}` as today.

### Tests (triage decision 6)

- `test_quality.py`: import path only.
- `test_quality_service.py` (no Postgres): sorted by name; `extensions` copied as a list; `builtin` true for a class whose module is `plumbline.connectors.builtin.x`; false for `plumbline.connectors.builtin_extra` and for a third-party module.
- `test_connectors_api.py`, `test_ui_mount.py` and the OpenAPI fixture pass unchanged.

### `schemas.py` (triage decision 7)

- A one-line docstring and no models, so every feature package has the same shape.

## Interfaces

```python
# features/quality/service.py
GATED: tuple[str, ...]; COUNTS: tuple[str, ...]; EVAL_COMMAND: str; NOT_MEASURED: dict
def load_quality(path: Path, running: dict) -> dict: ...
def list_connectors(connectors: dict[str, Any]) -> list[dict]: ...
```

## Data

none

## Risks / Open Questions

- none
