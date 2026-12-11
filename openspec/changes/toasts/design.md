## Context

Each page shows its own `role="status"` message (#212's table lists every one on `main`). Only the Unanswered page has Undo, backed by `POST /unanswered/{id}/restore`. Chats and collections are deleted at once with `DELETE /conversations/{id}` and `DELETE /collections/{id}` (`conversations/api.ts:58`, `collections/api.ts:41`), with no restore route. In-app routing is `navigate()` and `replace()` in `shell/route.ts`, which notify listeners, plus `popstate`. `@base-ui/react` 1.9.0 ships `toast` (provider, root, description, action, close, `createToastManager`).

## Decisions

### Base UI Toast behind one hook

- **Choice**: one `<Toaster>` region ("Notifications") mounted in `AppShell`, and `useToast()` as the only way to show a toast. Built on Base UI Toast's manager.
- **Alternatives**: an in-house component (the fallback #212 allows only if Base UI can't meet the rules); a new library (no new dependency without asking).
- **Why**: already installed and accessible by design. Pause on hover and focus, the limit and the F6 landmark are UNVERIFIED against Base UI 1.9.0; confirm in task 1.1 with tests. If one can't be met, that task stops and reports, and doesn't fall back silently.
- **ADR**: `docs/adr/0007-toasts-and-held-deletes.md` (task 4.2): one toast hook app-wide is a cross-cutting convention, like ADRs 0003 and 0006.

### Undo for chat and collection deletes: hold the request, send early when leaving

- **Choice**: `holdDelete(key, send)` hides the item at once and starts a 10 s timer; the toast carries Undo. When the timer ends, the request is sent. Undo before then cancels the timer and shows the item again.
  - **In-app navigation** (`navigate`, `replace`, `popstate`): every held delete is sent at once. Its toast stays up, but its Undo is removed, because the request has gone.
  - **Exception:** the navigation a delete causes itself doesn't send it. Deleting the chat you're viewing moves you to a new chat when the toast appears, and that move must not cancel Undo.
  - **`pagehide`** (tab close, reload, leaving the app): every held delete is sent with `fetch(url, {method: 'DELETE', keepalive: true})`.
- **Alternatives**: accept that a held delete is lost when the tab closes (the toast said "Deleted" and the item comes back); server-side soft delete with a restore route (exact, but a backend, API and database change on two tables). Both rejected in triage. `sendBeacon` is POST-only, so it can't send a `DELETE`.
- **Why**: the toast's "Deleted" stays true in every exit path the browser reports, without an API change.
- **Verified** 2026-12-10 with a probe page (`fetch` with `DELETE` and `keepalive` on `pagehide`), driven by Playwright. The server received the request on navigate, reload and close in Chrome, Edge, Firefox 159 and WebKit 27.2 (Playwright's build on Windows). Limits: this was automation, not a person closing a window, and not Safari on macOS.
- **ADR**: none.

### Held deletes: rules

- Several deletes inside 10 s each get their own timer, toast and Undo, and each is sent independently.
- A hidden item is filtered out of the list, not removed from it, so Undo brings it back where it was.
- If the person is viewing the chat being deleted, they move to a new chat when the toast appears, not 10 s later.
- A held delete whose request fails (on the timer or on navigation): the item shows again, and an error toast offers "Try again". That toast's dedupe key is per item (`delete-failed:<key>`), so failing twice updates the one toast instead of stacking two. A 404 counts as done.
- **Undo after the automatic move.** If the person was viewing the deleted chat, Undo brings it back and takes them back to it (`/app/chats/{id}`). Restoring it in the sidebar while they stay on the empty new chat is wrong.
- **A toast that goes away sends its delete.** When a held delete's toast is pushed out of the stack (the limit of 3), or closed with ×, a swipe or Escape, its delete is sent at once. The Undo button is the only way to undo. A fourth delete inside 10 s therefore sends the oldest one.
- **A collection pending deletion is hidden everywhere it can be chosen:** in the Documents panel, in the chat scope menu and as a chip on the document rows. A document whose only collections are held shows and counts as Unsorted, as it will once the delete is sent. A held id leaves the store when it is undone, when its send is confirmed (success or 404; the next collections load no longer has it) or when the send fails and the item is unhidden. If the chat scope has that collection selected, it resets to "All documents" when the toast appears, and Undo puts the selection back.

### Accepted gap: a failed `keepalive` send

If the tab closes and the `keepalive` request fails at that moment (offline, server down), the item is still there on the next visit. This is accepted, with no `localStorage` replay. It needs a closed tab and a failed request at the same instant, and the result is the item coming back, not data lost.

### Dismissed questions and documents

- **Choice**: dismissing a question is sent at once, as today. Its Undo calls `POST /unanswered/{id}/restore`, so nothing is held. Deleting a document keeps the confirmation dialog, sends at once, and shows a plain success toast with no Undo.
- **Why**: decided in #212. Restoring a document would mean re-indexing it.
- **ADR**: none.

### Guard against hand-made status messages

- **Choice**: a frontend test scans `src/` for `role="status"` and fails on any file outside an allowlist taken from #212's "stays" rows and "Stays inline" list.
- **Alternatives**: a lint rule (more machinery for a single check).
- **Why**: it's the smallest check that keeps the next hand-made message out.
- **ADR**: none.

## Interfaces

```ts
type Variant = 'success' | 'info' | 'warning' | 'error'
type ToastAction = { label: string; onClick: () => void }
type ToastInput = {
  variant: Variant
  title: string            // past tense, names the thing: "Deleted 'Q3 notes'"
  detail?: string          // one line: what it means or what to do; never raw server text
  mono?: string            // optional monospace line (e.g. a model id)
  actions?: [ToastAction, ToastAction?]
  hold?: boolean           // an undo window: the toast stays 10 s instead of 3
  key?: string             // same key updates the existing toast (dedupe, counted failures)
  onClose?: () => void     // the toast went away by any route: timer, Dismiss, swipe, Escape, or pushed out by the limit
}
function useToast(): { show(t: ToastInput): string; update(id: string, t: Partial<ToastInput>): void; dismiss(id: string): void }

/** Hide now, send after 10 s; Undo cancels; navigation or pagehide sends early. */
function holdDelete(opts: {
  key: string                       // e.g. "chat:cnv_…"
  url: string                       // DELETE target, also used for keepalive
  hide: () => void; unhide: () => void
  title: string                     // success toast title
  failedTitle: string               // error toast title when the send fails
  onDeleted?: () => void            // after the request succeeded, so the caller can reload what the delete changed
}): void
```

## Data

None.

## Risks / Open Questions

- Base UI Toast's support for pause-on-focus, the limit of 3 and the F6 landmark is UNVERIFIED; task 1.1 confirms it by test.
- WebKit was tested with Playwright's build on Windows, not Safari on macOS. Confirm by hand on the M1 once, during verification.
