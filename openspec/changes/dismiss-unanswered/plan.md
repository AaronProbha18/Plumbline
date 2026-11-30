## Task
3.1 `unanswered/api.ts` and `useUnanswered` carry `id`, the `dismissed` filter, and `dismiss` / `restore` calls, with tests.

## Scope
- api.ts: `id`, `dismissal_reason` on the item type; `listUnanswered(days, dismissed)`; `dismissUnanswered`, `restoreUnanswered` (throw on non-204, generic handling by the caller, guide s3.2).
- Hook: `useUnanswered(days, dismissed)` returns `dismiss`/`restore`, which call the API, show a generic message on failure and refresh on success. Guide read: frontend guide s3, s7.

## Not in scope
- UI controls (3.2, 3.3), sidebar count refresh (3.3); no vite proxy change needed (`/unanswered` prefix covers sub-paths).

## Files
| File | Change |
| --- | --- |
| frontend/src/unanswered/api.ts, useUnanswered.ts | as above |
| frontend/src/unanswered/api.test.ts, useUnanswered.test.tsx | tests |
| frontend/src/unanswered/UnansweredPage.test.tsx | item factory gets the new fields |

## Tests
- URLs for each filter combination; dismiss body and path; non-204 throws; generic message helper; hook exposes the new members.

## Checks to run
- `npm run lint && npm run build`; `npm test`

## Risks / Questions
- none
