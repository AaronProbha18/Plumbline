Issue: #114

Depends on #26 (closed: run-to-run variation method) and #113 (tokens in the eval; blocked on #112). Only the final eval-and-default task waits on #113. That eval runs on a different day from #112's and #200's evals: one answer-quality change per baseline.

## Why

Every answer sends the top 5 retrieved chunks, fixed in code. The routing spike measured that `top_k=3` cuts prompt tokens by 33% (DOCX) to 37% (PDF) for every model, but its estimate of the quality cost used BM25, not the real retriever. Making `top_k` a setting lets the real eval decide the default.

## What Changes

- `PLUMBLINE_TOP_K` in `Settings`: an integer from 1 to 20, default 5. Anything else refuses to start with a message naming the variable and the range.
- Every answering path reads it: chat, the Unanswered re-check, the starter-question check, and the eval runner (which already records `top_k` in the summary).
- `GET /quality` compares the summary's `top_k` with the running one; a difference marks the result not current, labelled "retrieved chunks" in the Quality view. A summary without `top_k` counts as 5 (every commit since the first answer graph used 5).
- The eval runs at `top_k=3` and `top_k=5`, twice each, with the baseline models. The default becomes 3 only by the rule in `eval-plan.md`; otherwise it stays 5 and `verification.md` says why.
- Docs: `docs/run/configuration.md` lists the variable.

## Non-Goals

- Model routing.
- Changing chunk size, overlap or the abstain threshold.
- A per-model upper bound read from the model's context length.
- Saved settings presets (#23).

## Capabilities

### New

- none

### Modified

- `cited-answering`: the number of retrieved chunks comes from `PLUMBLINE_TOP_K`.
- `quality-panel`: a `top_k` difference marks the result not current.

## Risk

| Area | Yes/No | Note |
| --- | --- | --- |
| Answer quality (retrieval, ranking, chunking, embeddings, prompts, graph) | Yes | Changes how many chunks reach the prompt when set, and possibly the default. Eval required (`eval-plan.md`). |
| Connector / ingestion | No | |
| Auth / document ACLs | No | |
| Public API or stream contract | Yes | `GET /quality`'s `config_differences` gains `"top_k"`; the frontend type and label follow. |
| Persistence / migration | No | |
| New external dependency or service | No | |

## Impact

- `core/settings.py`, `api/app.py` and `api/deps.py` (composition roots), `features/chat`, `features/unanswered` (re-check), `features/starter_questions` (the check that asks what answering would retrieve; not named in the issue), `evals/runner.py`, `answering/retrieval.py` (`DEFAULT_TOP_K` moves to `Settings`).
- `features/quality/service.py` and `schemas.py`; `frontend/src/quality/api.ts`, `frontend/src/connectors/ConnectorCard.tsx`.
- `docs/run/configuration.md`, `docs/run/eval-results.md`.
