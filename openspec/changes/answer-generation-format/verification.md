## Checks Run

Run this session on branch `feat/26-answer-generation-format` at `0d21792`, Postgres up (`docker compose up -d db`).

| Command | Result |
| --- | --- |
| `uv run ruff check .` (backend/) | All checks passed |
| `uv run ruff format --check .` (backend/) | 143 files already formatted |
| `uv run python -m pytest -q` (backend/) | 619 passed, 1 skipped in 172 s (the skip is the Ollama round trip, `llm` marker) |
| `npm run lint` (frontend/) | oxlint ran, no warnings or errors printed |
| `npm run build` (frontend/) | built in 2.09 s (chunk-size warning only) |
| `npm test` (frontend/) | 55 files, 464 tests passed |
| `openspec validate answer-generation-format` | Change is valid |
| `python scripts/check_links.py` | links ok (363 files) |
| `mkdocs build --strict` | built in 1.84 s, no errors |
| Drift check | N/A: no `db-change` label, no Alembic revision, no database change |

The new `ChatOllama` test has its dependency in CI: the backend job in `ci.yml` runs `uv sync --locked --extra ollama`.

Not run: no typechecker is listed in AGENTS.md for the backend. The eval was not re-run this session (see Eval Results).

## Scenario Coverage

| Spec scenario | Test |
| --- | --- |
| Answer format: Prompt carries the format and an example | `test_graph.py::test_prompt_asks_answer_first_with_worked_example` (also asserts "Never reply with citations alone") |
| Corrective retry: Citation-only reply is retried | `test_graph.py::test_citation_only_is_retried_then_answered` |
| Corrective retry: Citation-only twice abstains | `test_graph.py::test_citation_only_twice_abstains_after_two_calls` |
| Corrective retry: Answer without a valid citation is retried | `test_graph.py::test_text_without_valid_citation_is_retried_then_answered`, `test_text_without_valid_citation_twice_abstains` |
| Corrective retry: NOT_IN_SOURCES is not retried | `test_graph.py::test_not_in_sources_is_not_retried` |
| (`"[40] [c1]"` counts as citation-only, from tasks 1.3) | `test_graph.py::test_out_of_range_marker_plus_valid_is_citation_only` |
| Deterministic generation: Chat model sampling | `test_models.py::test_chat_model_temperature_is_zero_and_judge_has_no_override` (builds the real `ChatOllama`, asserts `.temperature == 0`) |
| Baseline models meet the trust gate: Gate met | Eval run, see below (not a unit test) |
| Reproducible report: Report written | `test_runner.py` (report holds the model ids and every metric per connector) |
| Reproducible report: Supporting chunk located | `test_scoring.py::test_support_rank_and_score_of_first_matching_chunk` |
| Reproducible report: Supporting chunk not retrieved | `test_scoring.py::test_support_not_retrieved_is_null` (and `test_support_unanswerable_is_null`) |
| Reproducible report: Retry recorded | `test_scoring.py::test_retry_rates_count_every_question_the_model_was_called_for`, `test_score_question_carries_retried`, `test_graph.py::test_retried_flag` |
| Reproducible report: Nothing retried | `test_scoring.py::test_retry_rescue_rate_is_none_when_nothing_retried` |
| (`/quality` ignores a null retry metric, from task 2.2) | `test_quality.py::test_retry_metrics_with_null_are_ignored` |

No uncovered scenario.

## Eval Results

Not re-run in this session. The "How to Run" runs need the reference M1 and were run by the owner; the evidence is the two committed summaries `evals/baselines/answer-generation-format/agf-run{1,2}.summary.json`, plus the full reports read for the failure-cause table. Both record commit `ff824fc`, the baseline's models (judge `ollama:qwen2.5:7b`), threshold 0.3, top_k 5, no sampling, judge agreement 1.0 / 0.9, result PASS. Code changes after `ff824fc` are docs and spec files only.

Baseline (7.4, commit `476445a`) -> run 1 / run 2, docx / pdf:

| Metric | Baseline | Run 1 | Run 2 | Pass rule |
| --- | --- | --- | --- | --- |
| Correctness | 0.767 / 0.700 | 0.867 / 0.967 | 0.900 / 0.967 | >= 0.80, **met** in both |
| Faithfulness | 0.897 / 0.875 | 0.931 / 0.931 | 0.931 / 0.897 | >= 0.80, **met** in both |
| Abstention | 1.000 / 1.000 | 0.900 / 1.000 | 0.900 / 1.000 | >= 0.80, **met** in both |
| Hit-rate@5 | 0.967 / 1.000 | 0.967 / 1.000 | 0.967 / 1.000 | tracked, unchanged |
| Latency p95 (s) | 61.0 / 58.0 | 60.0 / 48.6 | 44.5 / 73.3 | tracked only |
| `retry_rate` | n/a | 0.025 / 0.000 | 0.025 / 0.000 | tracked |
| `retry_rescue_rate` | n/a | 0.0 / null | 0.0 / null | tracked |

Where the gain came from: citation-only replies 4 / 1 -> 0 / 0 (docx / pdf), and pdf "abstained with the source retrieved" 6 -> 1. Details and the per-question failure table are in `eval-plan.md`.

Findings to carry into the PR (none breaks the pass rule):
- **docx `q31`** (unanswerable, "How long does standard shipping take?") is now answered in both runs: "Standard shipping takes 5 to 7 business days [c1]", citing the refund-timing table. The faithfulness judge marked it unfaithful. The baseline abstained. The cause is not isolated: the prompt and temperature changed together. Follow-up #143.
- The one retry per docx run was `q40` (unanswerable), which abstained correctly; `retry_rescue_rate` scores that as 0. Follow-up #142.
- pdf p95 latency was 48.6 s in run 1 and 73.3 s in run 2 (baseline 58.0 s); pdf made no retries, so this is not retry cost.

## Deviations

- Task 2.2 (`retried`, `retry_rate`, `retry_rescue_rate`) was added after triage at the owner's request, so the summary now carries three new metric keys. Design.md and task 2.1 said the summary is unchanged. `GET /quality` reads only the three gated metrics, and a test covers a `null` retry metric.
- `QuestionScore.retried` is `bool | None` (`None` = no model call), not `bool` as first specified.
- The prompt has an extra sentence, "Never reply with citations alone", now also in the `cited-answering` spec.
- `evals/README.md` was updated for the new report fields; `design.md` still says "summary unchanged" for 2.1 and was not edited.

## Verdict

PASS
