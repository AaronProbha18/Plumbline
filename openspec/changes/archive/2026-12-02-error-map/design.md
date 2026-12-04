## Context

After #88, request errors subclass `core.errors` bases (keeping `ValueError` where they had it). `api/app.py` on `main` maps them by hand:

| Route | Error | Status | Body |
| --- | --- | --- | --- |
| `POST /documents` | `UnsupportedFileType` | 415 | `str(exc)` |
| `POST /documents` | `ParseError` | 422 | `str(exc)` |
| `POST`, `PATCH /collections` | `InvalidName` | 422 | `str(exc)` |
| `POST`, `PATCH /collections` | `DuplicateName` | 409 | "A collection with this name exists" |
| `POST /unanswered/{id}/dismiss` | `ReasonRequired` | 422 | `str(exc)` |
| `PATCH /conversations/{id}` | `InvalidTitle` | 422 | `str(exc)` |

## Decisions

### One table in `api/errors.py`

- **Choice**: `ERROR_STATUS = {InvalidInput: 422, Conflict: 409, Unsupported: 415, NotFound: 404, ParseError: 422}` and `register(app)` adding one handler per entry that returns `JSONResponse({"detail": str(exc)}, status_code=...)`.
- **Alternatives**: One handler on `PlumblineError` with an `isinstance` chain (rejected: `ParseError` is not a `PlumblineError`, and a table is easier to read).
- **Why**: Status codes live in one place; routes stop catching.
- **ADR**: follows ADR 0005

### Keep bodies identical

- **Choice**: `DuplicateName` gets the default message "A collection with this name exists" (used when raised without arguments), so `str(exc)` reproduces today's body.

### Leave non-mapping code alone

- **Choice**: The 404 `if not found` checks, the samples loop's per-file `except (UnsupportedFileType, ParseError)` and the catch-all handlers in `/chat` and recheck stay.
- **Why**: None of them maps a `core.errors` class to a status code; changing them is new behaviour.

### Leaking library text

- `ParseError` and `UnsupportedFileType` messages may include library text (for example "unreadable PDF: …"). Bodies must stay identical, so they are kept; the per-class tests assert that no filesystem path or traceback appears for the corpus's corrupt files.

## Interfaces

```python
# plumbline/api/errors.py
ERROR_STATUS: dict[type[Exception], int]
def register(app: FastAPI) -> None: ...
```

## Data

none

## Risks / Open Questions

- Handler order: FastAPI picks the most specific registered class by MRO, so `InvalidName(InvalidInput, ValueError)` maps through `InvalidInput`. UNVERIFIED - confirm by the per-class tests in task 2.1.
