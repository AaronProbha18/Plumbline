## Task
1.1 Confirm #72 (PR #79) is merged and rebase on `main`. Re-grep for `new_public_id` callers and for request error classes (`class .*(Exception|ValueError)`); update `proposal.md` and `design.md` if #72 added any.

## Scope
- Guides read: none needed (no code touched; planning artifacts only).
- #72 / PR #79: MERGED 2026-12-02. Branch already merged with `origin/main` (merge commit made in preflight, resolved with no conflicts).
- Re-grep result over `backend/` (src, tests, migrations): #72 added no `new_public_id` callers and no request error classes. Callers and classes are exactly those in `design.md`.
- One discrepancy found: migration `0004_unanswered_questions.py:19` does NOT import `new_public_id`. It holds a local copy with the comment "Copy of ingestion.new_public_id: migrations must not import app code." `proposal.md`, `design.md` ("Migration import") and task 2.1 all say 0004 imports it and must switch to `plumbline.core.ids`.
- Second small gap: `ingestion.py:39` itself calls `new_public_id("doc")`, so after the move `ingestion.py` must import it from `plumbline.core.ids` (an import, not a re-export). Not mentioned in `design.md`.
- Edit `proposal.md`, `design.md`, `tasks.md` to match the findings (pending your decision below).

## Not in scope
- Any code change (tasks 2.1 onward).
- Rewriting the 0004 copy into an import (unless you decide otherwise; see Risks).

## Files
| File | Change |
| --- | --- |
| `openspec/changes/core-package/proposal.md` | Remove "including migration 0004" from the callers bullet and the Impact list; correct the Persistence risk note; add the `ingestion.py` self-import |
| `openspec/changes/core-package/design.md` | Rewrite "Migration import" decision: 0004 keeps its local copy; fix the Context caller list (0004 is not a caller); note `ingestion.py` imports from core |
| `openspec/changes/core-package/tasks.md` | Reword 2.1 to drop migration 0004; tick 1.1 on completion |

## Tests
- None (artifact-only task). Evidence is the grep output above plus `openspec status --change core-package` still showing the change complete.

## Checks to run
- `gh pr view 79 --json state,mergedAt`
- `git merge-base --is-ancestor origin/main HEAD`
- Grep: `new_public_id` and `class .*\((.*, )?(Exception|ValueError)\)` over `backend/`
- `openspec status --change core-package`

## Risks / Questions
- DECISION NEEDED: migration 0004 already deliberately avoids app imports. Options:

  | Option | Effect | Tradeoff |
  | --- | --- | --- |
  | A. Leave the copy (recommended) | 0004 unchanged; design/tasks corrected | Matches the existing migration rule; frozen migrations stay stable when `core` changes; two copies of a 3-line function |
  | B. Switch 0004 to import `core.ids` | Follows design as written | Contradicts the in-file rule; migration breaks if `core.ids` moves again |

  Plan assumes A. Say "B" and I will keep the design and task 2.1 as written instead.
