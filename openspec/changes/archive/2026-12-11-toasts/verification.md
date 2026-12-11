## Checks Run

Run in this session on `feat/212-toasts` (HEAD after the round-2 commits, `origin/main` merged). Backend is untouched (`git diff origin/main...HEAD` touches only `frontend/`, `docs/`, `openspec/`, `mkdocs.yml`), so backend checks were not run and are not claimed.

| Command | Result |
| --- | --- |
| `npm run lint` (frontend/) | pass, exit 0 |
| `npx tsc -b` (frontend/) | pass, exit 0 |
| `npm run build` (frontend/) | pass, exit 0 (chunk-size warning only) |
| `npm test -- --testTimeout=60000 --maxWorkers=3` (frontend/) | pass: 73 files, 621 tests. The raised timeout is because other worktrees load the machine; default 5 s timeouts were seen to flake under that load |
| `openspec validate toasts` | "Change 'toasts' is valid" |
| `python scripts/check_contrast.py` | contrast ok (docs site). App toast pairs are in `frontend/src/design-tokens.test.ts`, part of the vitest run |
| `python scripts/check_links.py` | links ok (478 files) |
| `mkdocs build --strict` | pass, exit 0 |
| `python scripts/check_external_hosts.py` | no external hosts loaded |
| `uvx pre-commit run --all-files` | pass, exit 0 |
| Drift check | N/A, no `db-change` label and no Alembic revision |

Not run: Safari/WebKit keepalive check by hand (goes with the #135 M1 run, per the user).
Note: `collections.dom` upload test flaked once during development under heavy parallel load; it did not recur in the final full run.

## Scenario Coverage

| Spec scenario | Test |
| --- | --- |
| toasts: Variants | `toast/toast.dom.test.tsx` "an error is also an alert with its title and detail, and the others are not"; token pairs in `design-tokens.test.ts` |
| toasts: Focus and keyboard | `toast.dom.test.tsx` "a toast is a region, does not take focus, F6 reaches the region, and Dismiss is a named button" |
| toasts: Auto-hide | `toast.dom.test.tsx` "success and info hide after 3 s, and after 10 s when held" |
| toasts: Pause | `toast.dom.test.tsx` hover, focus and "focus inside a toast pauses the timer too" |
| toasts: Sticky warnings and errors | `toast.dom.test.tsx` "warning and error stay until dismissed" |
| toasts: Limit | `toast.dom.test.tsx` "at most 3 are visible" |
| toasts: Same message twice | `toast.dom.test.tsx` "the same key updates the toast and restarts its timer" |
| toasts: Counted failures | `toast.dom.test.tsx` "failures of one kind become one counted toast"; `documents.dom.test.tsx` "several failed uploads become one toast with a count" |
| toasts: Each listed result | `documents.dom` (uploads), `collections/collections.dom` and `rows.dom`, `unanswered/unanswered.dom` and `useRecheckAllJob.dom`, `connectors/ConnectorsPage.dom`, `conversations/rename.dom`, `feedback/feedback.dom`, `hooks/copy.dom`, `chat/samples.dom`, `chat/useStarterQuestions.dom`, `shell/embeddingMarker.dom` |
| toasts: Document delete | `documents.dom.test.tsx` "delete removes the document from the list and the sidebar count", "a failed delete keeps the document and offers Try again in an error toast" |
| toasts: No hand-made status messages | `toast/statusGuard.test.ts` (both tests) |
| toasts: Undo in time | `toast/holdDelete.dom.test.tsx` "Undo before then cancels the request and shows the item again" |
| toasts: Navigation sends it | `holdDelete.dom.test.tsx` "in-app navigation sends it at once...", "popstate sends it too", "the move a delete causes ... sends nothing" |
| toasts: Toast closed or pushed out | `holdDelete.dom.test.tsx` "Dismiss sends it at once", "Escape ...", "the fourth delete pushes the oldest out and sends it" |
| toasts: Leaving the app | `holdDelete.dom.test.tsx` "pagehide sends every held delete with keepalive" |
| toasts: Send fails twice | `holdDelete.dom.test.tsx` "a failed send shows the item again with one Try again toast, also when it fails twice" |
| saved-conversations: Delete the open chat, then Undo | `conversations/delete-undo.dom.test.tsx` "deleting the open chat moves to a new chat when the toast shows, and Undo returns to it" |
| saved-conversations: Delete another chat | `delete-undo.dom.test.tsx` "deleting another chat hides it at once..." |
| document-collections: Selected in the chat scope | `collections/collections.dom.test.tsx` "a held delete leaves the chat scope, and Undo puts the selection back" |
| document-collections: Hidden while held | `collections.dom.test.tsx` "Delete asks first, then hides the collection with an Undo toast...", "a held collection leaves the chips on the rows..." |

No uncovered scenario.

## Eval Results

N/A per eval-plan (no retrieval, prompt or answer change).

## Deviations

- Roles: errors use Base UI `priority: 'high'` (one hidden `role="alert"`); other variants are announced by the polite viewport. The spec's "role=status otherwise" was dropped to avoid a double announcement, and the spec text was updated. Warnings are not alerts (spec says only errors). Needs reviewer confirmation.
- `holdDelete` has extra options beyond the design interface: `failedTitle` (required), `onDeleted`.
- The 10 s window comes from an explicit `hold` flag on the toast input, not the action label.
- Upload errors map to plain messages; raw server text is never shown. The frontend guide §3.2 was rewritten to match.
- Page load failures are inline with "Try again", not toasts (user decision, round 2).
- Backend returns 200 `created: false` for a duplicate upload (not 409); 409 with `code: embedding_model_mismatch` is the model mismatch. The copy "'name' is already indexed" could not be compared with #210's test because #210 was not on `origin/main` when checked. Compare once it lands.
- Held-collection ids are released when a fresh load no longer lists them (covers confirmed send and 404).
- `scripts/check_contrast.py` checks the docs site, so the toast colour pairs went into the app's `design-tokens.test.ts` instead.
- Success and info toasts hide after 3 s (was 6 s in the issue), with a thin countdown line that fills before the toast slides out; the line pauses with the timer, including when the window loses focus, and is hidden under reduced motion. Undo toasts stay 10 s; warnings and errors stay until dismissed. Spec, ADR 0007 and the frontend guide say so. Per user decision.
- `UploadOutcome.message` removed (no UI read it, and one value carried server text).
- Safari keepalive check pending the #135 M1 run.

## Verdict

PASS
