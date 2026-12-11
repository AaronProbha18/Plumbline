## Context

`generate` (`answering/graph.py`) classifies the first reply: `answer`, `abstain` (`NOT_IN_SOURCES`), `retry_no_text` or `retry_no_citation`. The two retry verdicts make one more call with a corrective instruction; if that still fails, the graph abstains. Without the retry, both retry verdicts would abstain at once. The eval records per question `retried`, `answerable`, `abstained`, `correct` (`evals/scoring.py`); `retry_rescue_rate` counts "retried, then answered", which credits answers whether or not they are right and scores a correct refusal as a miss.

## Decisions

### D1. Rescued, neutral, harmed

Counted against what the graph does without the retry (abstain):

| Retried question ends | Without the retry | Class |
| --- | --- | --- |
| answerable, answered, `correct` true | abstained | rescued |
| abstained (answerable or not) | abstained | neutral |
| answered, and `correct` false or the question is unanswerable | abstained | harmed |

Read from the full reports' per-question results; no runner change. A short script or notebook cell in `verification.md` shows the count, not a committed tool.

### D2. Decision rule

Totals across both runs and both connectors. Keep only if all hold: retried >= 5; rescued > harmed; rescued >= 10% of retried. Otherwise remove. Fewer than 5 retried is too little evidence to keep a path that almost never runs.

### D3. Removal

`generate` drops the retry: a verdict other than `answer` abstains after one call. The guarantee that a citation-only reply is never shown stays. The runner and scoring drop `retried`, `retry_rate` and `retry_rescue_rate`; the report spec drops them. Older committed summaries keep their fields (files are not rewritten). Then the baseline model eval: `llama3.1:8b`, docx and pdf, two runs, no metric lower than the latest baseline by more than run-to-run noise (#26's method).

### D4. Session and day

Runs need the owner's Ollama models and machine (the reference M1 for the baseline eval), after #112 merges, on a day with no other answer-quality change in its baseline (not #114's or #200's eval day).

## Interfaces

No new interface. If removed, the report's per-question result loses `retried`, and connector metrics lose `retry_rate` and `retry_rescue_rate`.

## Data

None.

## Risks / Open Questions

- Small-model runs on a CPU-only machine are slow; the dev model is chosen because it is the weaker model in use, not because it is the target.
- #116 and #205 plan around the retry; whichever lands second adjusts (comments on both).
