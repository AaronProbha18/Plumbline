## Checks Run

Run on 2026-12-02 from a worktree of `feat/72-scope-chat-collections` (Windows, Docker `db` up).

| Command | Result |
| --- | --- |
| `cd backend && uv run python -m ruff check .` | pass |
| `cd backend && uv run python -m ruff format --check .` | pass (75 files formatted) |
| `cd backend && uv run python -m pytest -q` | 349 passed, 1 skipped |
| `cd frontend && npm run lint` | pass |
| `cd frontend && npx tsc -b && npm run build` | pass |
| `cd frontend && npm test` | 437 passed (53 files) |
| `cd datamodel && uv run python -m pytest -q` | 47 passed, 4 skipped (Postgres tests need `DATAMODEL_TEST_DATABASE_URL`) |
| `openspec validate scope-chat-collections` | valid |
| `plumbline-drift` | **pending CI**: `make` and host `psql` are missing on this machine. During task 1.1 the migration and the generated `schema.sql` were applied to two scratch databases and their `information_schema.columns` compared, with no differences. That is supporting evidence, not the CI job. |
| Look at it (REVIEW.md, light and dark) | done by the reviewer in a browser, reported fine |

## Scenario Coverage

| Spec scenario | Test |
| --- | --- |
| Scoped answer | `test_scope_returns_only_in_scope_passages` (retrieval); `test_scope_collection_ids_reach_the_retriever` (API); `scope-note.dom.test.tsx` "a scoped answer says what was searched" |
| No passage from outside the scope | `test_scope_returns_only_in_scope_passages`, `test_scope_filters_before_ranking`, `test_empty_scope_returns_nothing_and_unsorted_only_unscoped` (`test_retrieval.py`) |
| All documents unchanged | `test_no_scope_keeps_the_two_argument_retriever` (unit); eval run below |
| Answer only outside the scope | `test_scoped_refusal_names_the_scope_and_is_recorded_with_it`; `scope-note.dom.test.tsx` "a scoped refusal offers Search all documents instead…" |
| Search all documents instead | `scope-note.dom.test.tsx` "…re-asks with All documents and keeps the scope"; `adapter.test.ts` "omits scope for All documents" |
| Empty scope | `test_empty_scope_streams_scope_empty_and_records_nothing`; `test_resolve_scope_drops_unknown_and_flags_empty`; `adapter.test.ts` "shows the scope_empty message…"; `scope-note.dom.test.tsx` "the empty-scope message offers All documents too" |
| Scoped refusal not on Unanswered | `test_scoped_refusal_is_not_listed`, `test_scoped_refusal_does_not_count_towards_a_listed_question`, `test_thumbs_down_on_a_scoped_answer_still_counts` (`test_unanswered.py`) |
| History unchanged by rename or delete | `test_scope_is_copied_on_answers_and_conversations_and_survives_rename_and_delete` (`test_conversations.py`) |
| Reopen a scoped chat | `scope.dom.test.tsx` "a reopened chat sends the scope it was saved with" |
| Keyboard and contrast | `scope-menu.dom.test.tsx` "opens and closes from the keyboard, and announces each choice with its state"; `design-tokens.test.ts` (new pairs are existing ones); looked at in a browser, light and dark |

## Eval Results

Run on M1 (Apple arm64), commit `489aef8`, All documents, every connector. Models match the baseline: chat `ollama:llama3.1:8b`, embeddings `ollama:nomic-embed-text`, judge `ollama:qwen2.5:7b`, threshold 0.3. Summary: `evals/baselines/scope-chat-collections/m1.summary.json`. Baseline: `evals/baselines/rename-to-plumbline/post-rename.summary.json`.

| Metric | Baseline -> result (docx / pdf) | Pass rule met? |
| --- | --- | --- |
| Retrieval hit-rate@5 | 0.967 -> 0.967 / 1.0 -> 1.0 | yes |
| Abstention | 1.0 -> 1.0 / 1.0 -> 1.0 | yes |
| Answer correctness | 0.667 -> 0.833 / 0.833 -> 0.733 | **no for pdf (-0.10)** |
| Latency p95 | 32.8 s -> 37.8 s (+15%) / 66.2 s -> 61.8 s (-7%) | **no for docx (over +10%)** |

The runner's own 0.80 gate (correctness, faithfulness and abstention each at least 0.80) gives a different split per connector:

| Connector | Baseline | This run | Detail |
| --- | --- | --- | --- |
| docx | FAIL (correctness 0.667) | **PASS** | correctness 0.833, faithfulness 0.828, abstention 1.0 |
| pdf | PASS | **FAIL** | correctness 0.733 is below 0.80; faithfulness 0.852 and abstention 1.0 pass |

So one connector passes the 0.80 gate and one fails it, and the run's overall result is FAIL. The plan's rule for this change is no drop against the baseline, not 0.80, so docx passing the gate does not offset pdf's drop. 

Strictly, two metrics break the pass rule in `eval-plan.md`. The run's own connector verdicts also swapped (docx PASS, pdf FAIL; the baseline was the reverse). On 2026-12-02 the change owner accepted both as run-to-run noise. The evidence for noise: retrieval and abstention are identical, the connectors moved in opposite directions, and earlier M1 runs of the same code on `rag-foundation` varied by as much (docx correctness 0.667 to 0.80, pdf 0.667 to 0.833, docx p95 32.8 s to 61.0 s). No noise band is recorded in any baseline, and no same-day control run on `main` was done. This is a waiver. No run measured a pass.

## Deviations

- The scope menu has no stand-alone "Selected collections" mode: ticking any collection selects it, and unticking the last returns to All documents. Choosing the "Selected collections" radio with nothing ticked does nothing. This avoids an empty selection that would search everything.
- `Turn.scope` and `ConversationDetail.scope` were added to the frontend types, and the "Added to Unanswered" note is hidden on scoped refusals, because the server skips them.
- `scope_empty` needed no change in `sse.ts` (the parser passes any event name); it is handled and tested in `adapter.ts`.
- Task 3.1 gives `done` a null `answer_id` for `scope_empty`.

## Verdict

PASS, with one recorded waiver: the eval correctness (pdf) and p95 latency (docx) results break the strict pass rule and were accepted as noise by the change owner (see Eval Results). `plumbline-drift` is pending CI. Without the waiver the verdict would be FAIL.
