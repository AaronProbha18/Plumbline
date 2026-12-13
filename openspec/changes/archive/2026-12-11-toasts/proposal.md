Issue: #212

Depends on #209 (PR #215): the toast variants use its theme tokens. Execution starts after #215 merges and `main` is merged into this branch once.

## Why

Feedback messages are hand-made in each component, each styled differently, some show raw server text, and only one offers Undo. One toast component and one hook give every action result the same look, timing, accessibility and wording.

## What Changes

- A "Notifications" toast region and a `useToast` hook on Base UI Toast (`@base-ui/react` 1.9.0, installed). Four variants with icons and #209 tokens; timing, pause on hover and focus, at most 3 visible, deduplication and counted failures; `role=alert` for errors and `role=status` otherwise; F6 reaches the region; a "Dismiss" button.
- Every message in #212's "Becomes a toast" list moves onto it. The "Stays inline" list and the "stays" rows of the issue's table don't change.
- Undo, per case, as decided in #212: dismissing a question calls the existing restore endpoint. Chat and collection deletes are held in the frontend for 10 s; a held delete is sent early on in-app navigation, and on `pagehide` with `fetch(…, {keepalive: true})`. Document delete gets a plain success toast and no Undo.
- A guard test fails if a hand-made `role="status"` message is left outside the allowed list.

## Non-Goals

- Server-side soft delete or a restore endpoint for chats and collections.
- Keeping held deletes across visits (`localStorage`).
- Tooltips (#213). The toast's × gets its tooltip there.
- Layout changes on the pages (#210).

## Capabilities

### New

- `toasts`: the region, the hook, variants, timing, limits, accessibility, the held-delete Undo, and the guard.

### Modified

- `saved-conversations`: chat delete is held for 10 s with Undo.
- `document-collections`: collection delete is held for 10 s with Undo.

## Risk

| Area | Yes/No | Note |
| --- | --- | --- |
| Answer quality (retrieval, ranking, chunking, embeddings, prompts, graph) | No | Frontend feedback only. |
| Connector / ingestion | No | The upload result only changes how it's shown. |
| Auth / document ACLs | No | |
| Public API or stream contract | No | Uses the existing `DELETE` and restore routes. |
| Persistence / migration | No | But a held delete can be lost if the tab closes and the `keepalive` send fails; see design. |
| New external dependency or service | No | Base UI is already installed. |

## Impact

- New: `frontend/src/toast/` (region, hook, held-delete helper, guard test).
- Call sites: `chat/FirstRun.tsx`, `collections/{CollectionActions,NewCollectionDialog}.tsx`, `connectors/ConnectorsPage.tsx`, `conversations/{ChatList,useConversations}.ts*`, `documents/DocumentsPage.tsx`, `feedback/FeedbackControls.tsx`, `unanswered/UnansweredPage.tsx`, `hooks/use-copy-to-clipboard.ts`, `chat/EmbeddingMismatchToast.tsx`, `shell/AppShell.tsx`.
