## Context

`scoring.py` already records `answerable`, `abstained` and `faithful` per question; `runner.py` sets `failed` to the gated metrics under 0.80; `features/quality/service.py` keeps only metric names from `failed`, and `ConnectorCard.tsx` builds its own text from them.

## Goals / Non-Goals

**Goals:** fail on any unfaithful answer to an unanswerable question; let a tracked case through without hiding it; make the list shrink when the fix lands.

**Non-Goals:** thresholds, golden sets, the judge; checking issue state on GitHub.

## Decisions

**D1. The rule.** An offender is a question with `answerable` false, `abstained` false and `faithful` false. A filter over existing scores; no new judge call. Not every answered unanswerable question: that is abstention = 1.000, which model variance breaks, and the abstention average gates it already.

**D2. Known failures.** `evals/known_failures.yaml`: a list of `{connector, id, issue, reason}`. The runner loads it before any connector runs and stops with an error naming the entry if `issue` is missing or not a positive integer. Issue state is not checked (no network at eval time); the README says to remove an entry when its issue closes.

**D3. Classification**, per connector, over the questions actually evaluated in this run:
- `new`: offender, not listed → connector FAIL, exit 1.
- `listed`: offender, listed → reported, not failing.
- `stale`: listed, evaluated in this run, not an offender → reported as "stale, remove from known failures", not failing.
A listed question not evaluated (a `--sample` run that skipped it, or its connector not run) is none of these.

**D4. Summary.** Per connector: `unfaithful_unanswerable: {new, listed, stale}` (lists of ids), and `failed_rule: "unanswered-unfaithful"` only when `new` is non-empty. `failed` stays the list of metrics. `result` is FAIL if `failed` or `failed_rule`.

**D5. Quality API.** `_connector` passes `failed_rule` through only if it is a known code; an unknown code is dropped from the entry but the connector's `result` stays FAIL. Older summaries without the field load unchanged.

**D6. Card.** `failedRule?: 'unanswered-unfaithful'` is a closed union in `api.ts`, with a `Record<FailedRule, string>` of lines, so adding a code without its line fails to type-check. A FAIL with no failing metric shows "Fails", not "Below bar"; with `failedRule`, the line explains why. A FAIL with no failing metric and no `failedRule` (an unknown code the API dropped) shows the fallback line "Failed: see the eval summary".

## Risks / Trade-offs

- A list entry can outlive its issue if nobody removes it → the stale report catches the fixed case; the README rule catches the rest.
- A judge false negative on q-level faithfulness now fails a run, not just nudges an average → the known-failures list is the escape valve, and each entry needs an issue.
