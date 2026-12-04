## Task
2.1 Rebase on `main` and run the PDF eval once on the machine that will do the post-change run. Record its metrics and the failing PDF question ids in `verification.md`. **Premise check:** if the failing questions are not mostly table questions (q16, q23, e-bike specifications, meeting action owners), stop and report before task 3.1. No code changes.

## Scope
- `git rebase origin/main` (10 commits ahead, including #26 answer-first prompt, temperature 0, corrective retry). Plan and verification commits are local-only so far (branch is not pushed), so the rebase is safe.
- Run `uv run plumbline-eval --connectors pdf --report <path outside the repo>` from `backend/`, with the same models, judge, threshold (0.3) and top-k that the post run (4.1) will use. Record host, models, judge, threshold, git commit in `verification.md`.
- Read per-question results from the full report JSON (`connectors.pdf.questions`; the runner already writes it, only the `.summary.json` omits it). No runner change.
- Copy `<report>.summary.json` to `evals/baselines/pdf-table-rows/pre.summary.json` (4.1 commits all three summaries; copying now avoids losing it).
- Write a "Baseline (2.1)" section in `verification.md`: metrics, failing question ids with the table / not-table call for each, the premise-check verdict.
- Guides read: connector development guide (eval and corpus rules); no code touched.

## Not in scope
- Any code change, any runner change, the post run, the DOCX run (4.1).
- Changing the golden set or the pass rule.

## Files
| File | Change |
| --- | --- |
| `openspec/changes/pdf-table-rows/verification.md` | Add "Baseline (2.1)" section |
| `evals/baselines/pdf-table-rows/pre.summary.json` | New: copy of the pre-run summary |

## Tests
- Evidence only: the summary file plus the per-question list. Pass condition for the task: the run completes with a gate result (exit 0 or 1; exit 2 means judge not validated: stop) and the premise check is recorded.

## Checks to run
```bash
git fetch origin && git rebase origin/main
cd backend
uv sync
uv run plumbline-eval --connectors pdf --report <scratch>/pre.json
# then list failing ids from <scratch>/pre.json -> connectors.pdf.questions
```
Needs the model env vars from the README (`PLUMBLINE_JUDGE_LLM` etc.) and the local Ollama models.

## Risks / Questions
- **Premise looks weak.** Committed #26 runs (`answer-generation-format/agf-run1`, `agf-run2`, commit `ff824fc`, Apple M1 arm64, judge `ollama:qwen2.5:7b`) show PDF correctness **0.967** both times, i.e. at most 1 of 30 answerable questions failing. Then (a) the failing set cannot be "mostly table questions" in any statistical sense, (b) `eval-plan.md`'s pass rule (correctness must rise by more than the variation: #26's figure is 0.000 for PDF correctness, so any rise) can rise by at most 0.033. The run decides, but expect the premise check to be thin or to stop the change.
- **Which machine?** Earlier committed baselines used a Windows CPU host and an M1 host with different results. The machine and judge for 2.1 must be the machine and judge for 4.1; I need you to name it (and the judge: README default is `llama3.1:8b`, #26 runs used `qwen2.5:7b`). I will not start the run until you do.
- Run time is about an hour; the run is long-lived and I will run it in the background.
- Rebase conflicts are unlikely (`openspec/changes/pdf-table-rows/` and a new `evals/baselines/` folder only), but I stop and report if there are any.
