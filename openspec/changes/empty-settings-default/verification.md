## Checks Run

Run in this session on the squashed branch unless marked otherwise.

- `docker compose up -d db`, then `uv sync --locked --extra ollama` (backend/) -> db healthy; `langchain-ollama`, `ollama` installed.
- `uv run python -m pytest -q -rs` (backend/) -> 786 passed, 1 skipped (`test_models.py:67`, needs a live Ollama on localhost:11434).
- `uv run ruff check .` -> All checks passed.
- `uv run ruff format --check .` -> 156 files already formatted.
- After review, added the whitespace-only cases for the five settings without a default and one docs sentence in `docs/run/configuration.md`. `uv run python -m pytest -q tests/test_settings.py tests/test_settings_docs.py` -> 34 passed; ruff check and format --check clean; `mkdocs build --strict` -> built with no warnings. The full suite was not re-run after this commit.
- `openspec validate empty-settings-default` -> valid.
- Red run, before the fix (reported by the implementation agent, run before the tests and the fix were squashed into one commit; not re-run here): the 12 new empty-value cases failed (6 variables x `""` and `"   "`). The value won over the default; the threshold and pool cases raised `InvalidSettingError`. The 3 `abc` invalid-value cases passed.
- `docker compose config` with a scratch `.env` holding `PLUMBLINE_EVAL_SUMMARY=` and the docs' `docker-compose.override.yml` (reported by the implementation agent, scratch files removed): `PLUMBLINE_EVAL_SUMMARY: /app/eval-summary.json`, the override's path. Not re-run here.
- Not run: frontend checks (no frontend change), eval (no `answer-quality-change` label), datamodel drift check (no `db-change` label).

## Confirms

- An empty or whitespace-only value for each of the six defaulted variables loads as its default; `PLUMBLINE_LLM`, `PLUMBLINE_EMBEDDINGS`, `PLUMBLINE_JUDGE_LLM`, `PLUMBLINE_MODEL_BASE_URL` and `PLUMBLINE_UI_DIR` follow the same rule through the one `_get` helper.
- Non-empty invalid values (`abc`) keep their existing errors.
- `.env.example` no longer ships an empty `PLUMBLINE_EVAL_SUMMARY=`, and Compose resolves the override's path over an empty `.env` value.
- No spec exists for this tier, so there are no scenarios to map.

## Deviation

None from the proposal. Behaviour change to note: a whitespace-only model setting or `PLUMBLINE_UI_DIR` now counts as unset; the proposal states this.

Verdict: PASS
