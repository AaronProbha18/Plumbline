Execution starts after #215 (#209) merges and `main` is merged into this branch once. If Base UI Toast can't meet a rule in 1.1, stop and report which one: no fallback library.

## 1. Toast foundation

- [x] 1.1 `Toaster` region ("Notifications") mounted in `AppShell`, and the `useToast` hook on Base UI Toast: variants, icons, tokens, roles, a "Dismiss" button, F6 landmark, 3 s / 10 s timing, pause on hover and focus, sticky warnings and errors, limit 3, key dedupe and counted failures. The variants' #209 colour pairs go into the app's contrast test (`frontend/src/design-tokens.test.ts`) in both themes (`scripts/check_contrast.py` checks the docs site, not the app). Tests for each, which also confirm the UNVERIFIED Base UI behaviour
- [x] 1.2 `holdDelete`: hide now, send after 10 s, Undo cancels; in-app navigation sends early (except the move a delete causes); a toast that's closed or pushed out sends; `pagehide` sends with `keepalive`; a failed send unhides, with one "Try again" toast per item and 404 counted as done. Tests, including four deletes and failing twice

## 2. Deletes and Undo

- [x] 2.1 Chat delete through `holdDelete`: hidden at once; the open chat moves to a new chat when the toast shows; Undo restores it and returns to it. Tests
- [x] 2.2 Collection delete through `holdDelete`: hidden from the Documents panel and the scope menu; a selected scope resets to "All documents" and comes back on Undo. Tests
- [x] 2.3 Document delete: the confirmation stays, then a plain success toast, no Undo. Unanswered: the dismiss Undo bar becomes a success toast with Undo calling the restore endpoint, using the shared 10 s window (today it's 8 s, `UnansweredPage.tsx:359`; the PR says so). Tests

## 3. Other results

- [x] 3.1 Uploads: a toast per file result, with several failures in one counted toast; network and server errors as error toasts with "Try again". Tests
- [x] 3.2 Management results: collection created and renamed (validation stays inline next to the field), re-check and Re-check all as info with "View", and Connectors re-check result and error. Re-check all progress ("Re-checking N of M") stays inline as `role="status"`; only its final result is a toast. A job that ends succeeded with no result ends the progress and shows "Re-check all finished."; a single-row Re-check no longer hides a running Re-check all's progress or its final summary. Tests
- [x] 3.3 Chat-side results: chat renamed, feedback sent, copied to clipboard, sample documents indexed (and the FirstRun error with "Try again"), starter questions ready, embedding-model mismatch as a warning (the sidebar marker stays). Tests

## 4. Guard

- [x] 4.1 A test that fails on any hand-made `role="status"` outside the allowlist (#212's "stays" rows and "Stays inline" list)
- [x] 4.2 Docs (AGENTS.md rule 7): `docs/use/index.md` gets a short section on toasts, saying Undo lasts 10 s and closing the tab sends a pending delete. `docs/guides/frontend-development-guide.md` gets the `useToast` interface, when to use a toast and when to keep a message inline (the design's split), and how to add a `role="status"` exception to the guard's allowlist. `docs/adr/0007-toasts-and-held-deletes.md` records one toast hook app-wide and held deletes with Undo (ADRs 0003 and 0006 set the precedent for app-wide UI patterns). `python scripts/check_links.py` passes

If #213 has merged, the toast × uses its tooltip ("Dismiss"), not a native `title=`.
