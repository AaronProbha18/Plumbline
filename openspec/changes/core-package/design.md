## Context

ADR 0005 defines the layers; `core` is the bottom layer: no I/O, no imports from other `plumbline` packages. Today `new_public_id` is in `ingestion.py` and is imported by `collections.py`, `conversations.py`, `feedback.py`, `unanswered.py` and migration `0004`. Request errors: `InvalidName(ValueError)`, `DuplicateName(ValueError)` in `collections.py`; `InvalidTitle(ValueError)` in `conversations.py`; `ReasonRequired(Exception)` in `unanswered.py`; `UnsupportedFileType(Exception)` in `ingestion.py`.

## Decisions

### Keep the old base class alongside the new one

- **Choice**: `class InvalidName(InvalidInput, ValueError)` and likewise for the other `ValueError` subclasses; `PlumblineError` derives from `Exception`.
- **Alternatives**: Replace `ValueError` with the new base (rejected: any `except ValueError` path, in our code or a library's validator, would silently stop matching, which is a behaviour change).
- **Why**: Zero behaviour change in this step; the next issue (single error map) can drop `ValueError` once every route maps by the new bases.
- **ADR**: follows ADR 0005

### No re-export from ingestion

- **Choice**: Remove `new_public_id` from `ingestion.py`; all callers import `plumbline.core.ids`.
- **Why**: The issue's third acceptance criterion; a re-export would keep the dependency hidden.

### Migration import

- **Choice**: Migration `0004` imports from `plumbline.core.ids`. Its SQL and the ids it generates are unchanged.
- **Note**: Migrations importing app code is existing practice here; making `0004` self-contained is out of scope.

### Boundary test

- **Choice**: A test in `test_boundaries.py` walks `core/*.py` and fails on imports of `psycopg`, `fastapi`, `httpx` or any `plumbline.*` other than `plumbline.core`.

## Interfaces

```python
# plumbline/core/ids.py
def new_public_id(prefix: str) -> str: ...  # body moved unchanged

# plumbline/core/errors.py
class PlumblineError(Exception): ...
class NotFound(PlumblineError): ...
class Conflict(PlumblineError): ...
class InvalidInput(PlumblineError): ...
class Unsupported(PlumblineError): ...
```

## Data

none

## Risks / Open Questions

- #72 (PR #79) adds code that may create ids or errors; task 1.1 re-greps after the rebase.
