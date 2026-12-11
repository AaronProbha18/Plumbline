Starts after #204 (#112) merges: merge `main` in once, then begin, in the owner's model session.

## 1. Measure

- [ ] 1.1 Run the two `qwen2.5:1.5b` evals (`eval-plan.md`); commit both summaries under `evals/baselines/retry-small-model/` with the #184 names; in `verification.md`, record `retry_rate`, `retry_rescue_rate` and rescued / neutral / harmed per run and connector, with the count shown from the reports.
- [ ] 1.2 Apply the decision rule (design D2) and record the totals and the decision in `verification.md`. Keep: skip group 2 and do task 3.1. Remove: do group 2, then 3.1.

## 2. Remove (only if the rule says remove)

- [ ] 2.1 `answering/graph.py`: drop the retry; a non-`answer` verdict abstains after one call (D3). Update the `cited-answering` spec delta: REMOVED "Corrective retry before abstaining", with its citation-only guarantee kept. Tests: citation-only and uncited replies abstain after exactly one call; `NOT_IN_SOURCES` unchanged.
- [ ] 2.2 `evals/scoring.py` and `evals/runner.py`: drop `retried`, `retry_rate`, `retry_rescue_rate`; `answer-evaluation` spec delta MODIFIED "Reproducible report" without them. Tests updated. Test: an older summary that still has `retried`, `retry_rate` and `retry_rescue_rate` loads in `GET /quality` and in the eval tooling that reads summaries, unchanged.
- [ ] 2.3 Baseline-model eval without the retry, two runs, docx and pdf (`eval-plan.md` pass rule); commit the summaries; record in `verification.md`, including whether docx q31 was answered or refused (#143).

## 3. Docs

- [ ] 3.1 Keep: backend guide's answering section records the numbers and the reason. Remove: `docs/architecture/overview.md` and the backend guide no longer describe the retry. `mkdocs build --strict`, `check_links.py`.
