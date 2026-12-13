# Verification: litellm-model-calls

Verified at commit `1b1d7ec` on `refactor/112-litellm`. All checks below ran in this session unless a row says otherwise.

## 1.1 Embedding parity

LangChain `OllamaEmbeddings` (`ollama:nomic-embed-text:latest`) vs `litellm.embedding` (`ollama/nomic-embed-text:latest`, litellm-core 1.112.0), every chunk of the sample corpus (pdf and docx, default chunker): 41 chunks.

| Statistic | Cosine |
| --- | --- |
| min | 1.0 |
| mean | 1.0 |

The gate threshold is 0.9999 per chunk, so it passed. This section was written during task 1.1 and was not re-run during verification.

## Checks Run

| Command | Result |
| --- | --- |
| `uv sync --locked` (backend/) | OK, 127 packages checked, lock unchanged |
| `uv run ruff check .` (backend/) | All checks passed |
| `uv run ruff format --check .` (backend/) | 166 files already formatted |
| `uv run pytest -q` (backend/, Postgres up via `docker compose up -d db`) | 877 passed, 1 skipped (the `llm` roundtrip, which needs Ollama env vars), 328 s. An earlier full run in the same session gave the same counts in 471 s. |
| `PLUMBLINE_LLM=ollama:llama3.2:3b PLUMBLINE_EMBEDDINGS=ollama:nomic-embed-text uv run pytest -q -m llm tests/test_models.py` | 1 passed (real Ollama roundtrip for chat and embeddings) |
| `openspec validate litellm-model-calls` | Change is valid |
| `uv run --no-project --with-requirements docs-requirements.txt mkdocs build --strict` | Built, no warnings |
| `python scripts/check_links.py` | links ok (454 files) |
| `uvx typos` | exit 0, no findings |
| `python scripts/check_lock_denylist.py backend/uv.lock` | exit 0 on the real lock |
| `python scripts/check_lock_denylist.py <copy of uv.lock with litellm-core 1.107.0>` | exit 1: "forbidden in ...: litellm-core 1.107.0" |
| `grep -c 'name = "litellm"' backend/uv.lock` | 0 (full `litellm` absent) |

Not run: frontend `npm run lint`, `npm run build`, `npm test` (no frontend files changed); `sh scripts/smoke.sh`; `docker build`. The issue has no `db-change` label and the change adds no Alembic revision, so the drift check does not apply.

## Scenario Coverage

All tests are in `backend/tests/`.

| Spec scenario | Test |
| --- | --- |
| Boundary | `test_boundaries.py::test_only_infra_models_imports_litellm`, `::test_nothing_imports_langchain_model_initialisers_or_langchain_ollama` (evidence cases in `test_boundaries_evidence.py`) |
| Same shape to callers | `test_models.py::test_chat_judge_sweep_and_ping_get_the_same_shape`, `::test_retry_message_list_maps_roles`, `::test_ollama_roundtrip` (real Ollama) |
| No network on import | `test_models.py::test_importing_the_app_makes_no_network_request_and_selects_the_bundled_price_map` |
| Translation | `test_models.py::test_ids_translate_on_the_first_colon`, `::test_tagged_id_keeps_its_tag` |
| No provider branches | `test_models.py::test_infra_has_no_provider_branches`, `::test_the_provider_branch_check_catches_ordinary_branches` |
| Unknown provider | `test_models.py::test_unknown_provider_fails_naming_the_supported_set`, `::test_app_startup_rejects_an_unknown_provider`, `::test_eval_runner_rejects_an_unknown_provider` |
| Explicit parameters | `test_models.py::test_chat_call_pins_temperature_and_context_length`, `::test_judge_call_pins_its_own_temperature` |
| Bundled price map | `test_models.py::test_importing_the_app_makes_no_network_request_and_selects_the_bundled_price_map` (asserts the bundled map is selected); `Dockerfile` sets `LITELLM_LOCAL_MODEL_COST_MAP=True` (not tested by a build) |
| Pin | No pytest. Evidence: `backend/uv.lock` has `litellm-core` 1.112.0 with hashes and no `litellm` package (see Checks Run). |
| Compromised release | No pytest. Evidence: `scripts/check_lock_denylist.py` in the CI backend job, shown failing on a doctored lock (see Checks Run). |
| Cooldown | No pytest. Evidence: `exclude-newer = "7 days"` in `backend/pyproject.toml`. Whether uv enforces it was not tested here. |
| Embedding parity | Task 1.1 result above (41 chunks, min cosine 1.0) |
| Eval | Eval Results below |

## Eval Results

Run on the reference M1 (arm64, macOS) by the user, `uv run plumbline-eval` at commit `06084c6`, models `ollama:llama3.1:8b`, `ollama:nomic-embed-text`, judge `ollama:qwen2.5:7b`, threshold 0.3, no sampling, 3056 s. Summary committed as `evals/baselines/litellm-model-calls/112-m1-run1-pass.summary.json` (result PASS, both connectors PASS). I did not run this eval myself. I read the summary and compared it with the committed baselines.

Baseline: `99-m1-run1-pass` (2026-12-09), which is newer than #26's two runs. Tolerances from `eval-plan.md`.

| Metric | Baseline (#99) | Result | Delta | Tolerance | Met |
| --- | --- | --- | --- | --- | --- |
| pdf correctness | 0.967 | 0.967 | 0 | 0.01 | yes |
| pdf faithfulness | 0.931 | 0.931 | 0 | 0.034 | yes |
| pdf abstention | 1.0 | 1.0 | 0 | 0.01 | yes |
| pdf hit_rate | 1.0 | 1.0 | 0 | 0.01 | yes |
| pdf retry_rate | 0.0 | 0.0 | 0 | 0.01 | yes |
| docx correctness | 0.9 | 0.867 | 0.033 | 0.033 | at the limit |
| docx faithfulness | 0.931 | 0.931 | 0 | 0.01 | yes |
| docx abstention | 0.9 | 0.9 | 0 | 0.01 | yes |
| docx hit_rate | 0.967 | 0.967 | 0 | 0.01 | yes |
| docx retry_rate | 0.025 | 0.025 | 0 | 0.01 | yes |

docx correctness is one question (1 of 30 answerable, 0.033). It sits exactly on the tolerance, so it passes only if the tolerance is inclusive. Context:

- Against #26 run 1 (0.867) the delta is 0. #26 run 2 and #99 both scored 0.9, so #26's own two runs differed by the same one question.
- A control run of the code before the change (commit `608e877`, same M1, same day) scored docx correctness 0.9 and matched the baseline on every other metric. I read its summary in this session. That file was not kept, so it is not committed.
- The pass rule says to re-run `main` on the same day if a metric misses. The control run is that re-run, and it matches the baseline.

Pre-conditions: embedding parity passed (min cosine 1.0 against 0.9999); request parameters match the recorded LangChain values (`design.md`, section 1.2).

## Deviations

- Judge temperature 0.8 was taken from Ollama's documented default (`modelfile.mdx`: "temperature ... (Default: 0.8)"), because LangChain sent none and `qwen2.5:7b` lists no Modelfile temperature. This was checked on the local Ollama 0.40.16, not on the M1. The M1 eval ran with 0.8 pinned and passed, which is consistent with it but does not prove the old effective value was 0.8.
- `exclude-newer = "7 days"` re-resolved the lock and downgraded one unrelated package (51.0.1 to 51.0.0).
- `core/settings.py` is unchanged from `main` in behaviour: the environment snapshot and the import-time env write were removed after review. `infra/models.py` sets `LITELLM_LOCAL_MODEL_COST_MAP` itself, through one named `os.environ` exception that a boundary test pins to exactly one line.
- Three spec scenarios (Pin, Compromised release, Cooldown) are covered by lock content, a CI script and a config setting, not by a pytest. A pytest for the denylist script would close the Compromised release gap.
- The spec's Eval scenario was run by the user on the M1, not by this session.

## Verdict

PASS

The one judgement call is docx correctness at exactly the tolerance, with a same-day control that matches the baseline. A stricter reading of "within" (strictly below) would turn this into a re-run request. Scenarios without a pytest are listed under Deviations.

## After merging main

`origin/main` (`aff5ce9`) was merged into the branch. Re-run on the merged tree: backend `ruff check` and `ruff format --check` clean; `uv run pytest -q -n auto` 953 passed, 1 skipped; `mkdocs build --strict`, `check_links.py`, `uvx typos` and `openspec validate` clean; `check_lock_denylist.py` exit 0 on the re-resolved lock. The eval was not re-run after the merge, because the merged changes do not touch prompts, retrieval, chunking or model calls.
