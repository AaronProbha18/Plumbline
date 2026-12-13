Issue: #236

## Why

#143's q31 regression passed every gate, because abstention and faithfulness are averages. One confident answer to an unanswerable question, with a citation that doesn't support it, slips through.

## What Changes

- The eval fails a connector when an unanswerable question gets an answer the faithfulness judge marks unfaithful, whatever the averages are. Output and summary name the question.
- A committed known-failures file (`evals/known_failures.yaml`) lists offenders already tracked by an open issue. Listed offenders are reported, not failing. An entry without an issue number stops the run. A listed question that was evaluated and no longer trips the rule is reported as stale.
- One entry today: docx q31 → #143.
- The summary gains `unfaithful_unanswerable` (new, listed, stale) and `failed_rule` per connector.
- The Connectors card shows "Failed: an unanswerable question got an unfaithful answer (see the eval summary)" when `failed_rule` is present.

Not changed: thresholds, golden sets, the judge. The runner does not check GitHub for issue state.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `answer-evaluation`: the unfaithful-unanswerable rule and the known-failures list.
- `quality-panel`: the rule's failure line on the Connectors card.

## Impact

- `backend/src/plumbline/evals/` (scoring, runner), `evals/known_failures.yaml`
- `backend/src/plumbline/features/quality/service.py`
- `frontend/src/quality/api.ts`, `frontend/src/connectors/ConnectorCard.tsx`
- `evals/README.md`
