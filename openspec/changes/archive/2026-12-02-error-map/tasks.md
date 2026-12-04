## 1. Prerequisite

- [x] 1.1 Confirm #88 (PR #105) is merged and rebase on `main`. Re-read `api/app.py` and update the table in `design.md` if any mapping changed.

## 2. Error map

- [x] 2.1 Tests first: one API test per row of the design table, asserting today's status code and exact body, and that no filesystem path or traceback appears. They pass before the refactor.
- [x] 2.2 Add `api/errors.py` (table and `register`), give `DuplicateName` its default message, register it in `app.py`, and remove the mapping `try`/`except` blocks. 2.1 and the full suite pass unchanged; add a `test_boundaries.py` check that `api/app.py` has no `except` naming a `core.errors` class or `ParseError` outside the samples loop.

## 3. Docs

- [x] 3.1 Backend guide's error-handling note and `docs/architecture/overview.md`: errors are raised by services and mapped once in `api/errors.py`.
