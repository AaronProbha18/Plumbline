## Task
3.2 `GET /starter-questions` (repeatable `scope`) in `features/starter_questions/{routes,schemas}.py`, through `collections_service.resolve_scope`. Tests: at most three, different documents, newest first; collection scope only; a document in two collections serves both; deleted document gone; unknown scope ids give an empty list; no internal ids. Byte cases in `test_response_bytes.py` (empty list `{"questions":[]}`, all documents, a collection); OpenAPI fixture regenerated.

## Scope
- Guides read: backend development guide (1.1, 2.1, 2.2, 8), ADR 0005, `design.md` "Serving".
- `schemas.py`: `StarterQuestion {question, document_id, document_title}`, `StarterQuestionsResponse {questions}`.
- `repo.pick(conn, limit, collection_ids)`: one random question per document (`DISTINCT ON (d.id) ... ORDER BY d.id, random()`), then newest documents first, `LIMIT 3`; `collection_ids` filters with `IN (SELECT document_id FROM document_collections WHERE collection_id = ANY(...))`, so a document in two collections appears once.
- `service.list_questions(conn, scope)`: `collections_service.resolve_scope`, then `repo.pick`; constant `SERVED = 3`.
- `routes.py` and `create_app()` includes the router. Guide 2.1 gets one table row. OpenAPI fixture regenerated (only additions).

## Not in scope
- Overview docs and the background-jobs spec list (4.1); the frontend welcome screen (#147).

## Files
| File | Change |
| --- | --- |
| `backend/src/plumbline/features/starter_questions/{schemas,routes,repo,service}.py` | endpoint |
| `backend/src/plumbline/api/app.py` | include the router |
| `backend/tests/test_starter_questions_api.py` | new, db tests |
| `backend/tests/test_response_bytes.py` | byte cases |
| `backend/tests/fixtures/openapi.json` | regenerated |
| `docs/guides/backend-development-guide.md` | 2.1 table row |

## Tests
- Empty `{"questions":[]}`; at most three, distinct documents, newest first over five documents; random pick varies across calls; a document without questions skipped; exact response keys (no internal id); collection scope; a document in two collections serves both and appears once for both; unknown ids empty; unknown next to known is dropped; empty collection empty; a deleted document gone (and its rows).
- Byte cases: empty, all documents, a collection, unknown scope.

## Checks to run
- `cd backend && uv run ruff check . && uv run ruff format --check . && uv run python -m pytest -q -rs`
- `uvx pre-commit run --files <changed files>`

## Risks / Questions
- `scope=` (empty string) is passed through as an unknown id and gives an empty list, like `POST /chat` would drop it; not special-cased.
