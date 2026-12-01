## Checks Run

| Command | Result |
| --- | --- |
| `backend/.venv/Scripts/python -m ruff check .` (backend/) | All checks passed |
| `backend/.venv/Scripts/python -m ruff format --check .` | 77 files already formatted |
| `backend/.venv/Scripts/python -m pytest -q` | 348 passed, 1 skipped |
| `npm run lint` (frontend/) | clean (oxlint) |
| `npm run build` | built, chunk-size warning only |
| `npm test` | 51 files, 430 passed |
| `python scripts/check_links.py` | links ok (243 files) |
| `openspec validate model-status` | valid |
| Drift check | N/A: no `db-change` label, no Alembic revision |

`uv run` fails here (trampoline error), so the venv interpreter was called directly.

## Scenario Coverage

| Spec scenario | Test |
| --- | --- |
| Provider unreachable | `test_model_status.py::test_ollama_unreachable`, `test_model_status_api.py::test_no_internals_in_response` |
| Model not present | `test_model_status.py::test_ollama_model_missing` |
| Cached | `test_model_status_api.py::test_cached_within_30s_and_refresh_bypasses`, `test_cache_expires` |
| Health stays fast | `test_model_status_api.py::test_health_does_not_call_the_check` |
| Footer shows the configured model / Model shown as configured | `Sidebar.test.tsx` "shows the model id above the Docs link", "starts as Checking and never says Configured" |
| Active model / Unavailable model | `Sidebar.test.tsx` "shows the checked status in words, with the reason in the tooltip and accessible name" |
| Provider comes back | `health.dom.test.tsx` "recovers from unavailable to active on the 60 s re-check, without a reload" |
| Status announced and readable | `Sidebar.test.tsx` accessible-name test; `design-tokens.test.ts` 4.5:1 pair `--destructive` on `--card` |
| No model name available | `Sidebar.test.tsx` "shows nothing when there is no model, or the request failed" |
| Health reports the model | `test_health.py::test_health_reports_chat_model` |

## Eval Results

N/A per eval-plan (reachability check; retrieval, prompts and answers unchanged).

## Deviations

- Generation fallback for non-Ollama providers runs in a worker thread with a 10 s limit (no native timeout via `models.chat_model()`); the abandoned thread is the ceiling. Marked `ponytail:` in code.
- A failed `/models/chat/status` request in the UI shows Unavailable, "Model check failed"; the design is silent.
- `model_status.py` added to `CONFIG_READERS` in `test_boundaries.py` (it reads `PLUMBLINE_MODEL_BASE_URL`).
- UNVERIFIED: langchain-ollama's own default base URL (the check does not depend on it). Ollama `/api/tags` shape and `:latest` matching were confirmed against a live Ollama by the executor, not re-run in this verify.
- Model card viewed in a browser (REVIEW.md "Look at it"): confirmed by the user, not by this session.

## Verdict

PASS
