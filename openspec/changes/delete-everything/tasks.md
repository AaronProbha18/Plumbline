## 1. Backend

- [x] 1.1 `prune_finished(conn, kind)` in `infra/jobs.py`, called in the same transaction from `_finish`, the stale-runner path and `recover_interrupted`. Tests: 21 finished rows become 20, queued and running rows are untouched, and the startup path prunes
- [x] 1.2 New `features/data/` (routes, service, repo, schemas): `POST /data/delete-everything` with the exact-phrase check (422 otherwise), one transaction, the proposal's table list, counts in the response. Tests for history-only, with documents (collections kept), wrong or missing `confirm`, and an active job that survives and finishes
- [x] 1.3 Contract: response model in the OpenAPI fixture and `test_response_bytes.py`, a test that an `OPTIONS` preflight gets no `Access-Control-Allow-Origin`, and a test that a `Content-Type: text/plain` request with a valid JSON body gets 422 and deletes nothing (if FastAPI accepts it, a small dependency on this route alone checks the content type; no app-wide middleware)
- [x] 1.4 A running `starter_questions` job survives delete-everything with `include_documents`: it finishes without failing and the deleted documents get no questions, the way Re-check all treats a missing item. Test first; change `starter_questions/service.py` only if the test shows it fails or records a failure for a deleted document

## 2. Frontend

- [x] 2.1 Sidebar "Settings" item above the model card, and the `/app/settings` route. Tests
- [x] 2.2 Settings page, "Your data" section and danger card, with the deleted and kept lists worded exactly as the proposal's "card wording", "Also delete documents", and the candidates-file line. The header keeps its theme switch; no second one in the page body. Tests
- [ ] 2.3 Confirm alertdialog: focus in the field, disabled until `delete everything`, Escape or Cancel sends nothing; on success a toast (or an inline status if #212 hasn't merged) and an empty new chat, including when the person was viewing a chat; if documents were deleted, the scope switcher resets to "All documents". Tests

## 3. Docs

- [ ] 3.1 `docs/run/privacy.md`, `docs/run/your-data.md`, the README retention sentence and `docs/architecture/overview.md`: keep-until-deleted, the Settings action and what it deletes, job pruning, and the candidates file. `mkdocs build --strict`, `scripts/check_links.py` and typos pass
