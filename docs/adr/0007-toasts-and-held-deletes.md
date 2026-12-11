# ADR 0007: Toasts and held deletes

## Status

Accepted. Introduced by the `toasts` change (issue #212).

## Context

Results were shown by hand: a `role="status"` line in each page, an Undo bar
on the Unanswered page, and a mismatch banner on the chat page. Each had its
own timing, wording and placement. Deleting a chat or a collection was final
at once, and the backend has no restore endpoint for either.

## Decision

- **One toast hook app-wide.** `toast/useToast.ts` exports `useToast()`, which
  returns `{ show, update, dismiss }` over one module-level Base UI toast
  manager. A single `<Toaster />`, the first child of `AppShell`, renders
  them. Call sites need no provider above them and may run in effects. The
  manager does not queue, so the Toaster must mount before any caller.
- **Base UI Toast, no other library.** It supplies the region landmark with
  F6, pause on hover and focus, a stack limit of 3 and in-place update by key.
  Over the limit, the oldest toast is closed.
- **Variants set the timing.** Success and info close after 3 s, warning and
  error stay until closed, and a toast with `hold: true` (a held delete, a
  dismissed question: an undo window) lasts 10 s. The action's label does not
  matter. Each toast is announced once: an error is Base UI `priority: high`
  (one hidden `role="alert"`, the toast itself an `alertdialog` that assistive
  tech sees once the region has focus); the others are announced by the
  region's polite live region.
- **Held deletes, in the frontend.** `toast/holdDelete.ts` hides the item at
  once and sends the `DELETE` after 10 s. Undo cancels it. It is sent early on
  in-app navigation, when the toast is closed, swiped, dismissed with Escape
  or pushed out of the stack, and on `pagehide` as `fetch` with
  `keepalive: true`. A failed send shows the item again with an error toast
  and "Try again"; a 404 counts as done.
- **Dismissing a question is not held.** It is sent at once and Undo calls the
  existing restore endpoint. Deleting a document is sent at once with a plain
  success toast, because restoring it would mean re-indexing it.
- **A guard test.** `toast/statusGuard.test.ts` fails on any `role="status"`
  outside a per-file allowlist.

## Consequences

- Closing the tab sends a pending delete, so a tab closed during the 10 s
  does not undo it. If the `keepalive` request fails at that moment (offline),
  the item is still there on the next visit. This is accepted, with no
  `localStorage` replay.
- A held item is filtered out of its list, not removed, and a held collection
  is hidden in the Documents panel, the chat scope menu and the chips on the
  document rows through a module store (`collections/held.ts`); a document left
  in no collection counts as Unsorted meanwhile. The id leaves the store on
  Undo, on a confirmed send and on a failed one.
- Validation next to a field, loading and empty states, per-row state and the
  running progress of Re-check all stay inline. So does a page or list that
  cannot load its data: it is an empty state, shown as "Couldn't load X." with
  a Try again button (Documents and collections, Connectors and quality,
  Unanswered, the chat list).
- Toast copy never shows raw server text; 5xx details stay hidden (guide 3.2).
