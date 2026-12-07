Issue: #147

Depends on #144 (merged): `GET /starter-questions?scope=col_...` returns `{"questions": [{"question", "document_id", "document_title"}]}`, up to three, an empty list when there are none.

## Why

The empty chat offers fixed prompts that ignore what was uploaded, and "Summarise the main points of my documents" is a question top-k retrieval answers badly. #144 now stores checked questions per document; the welcome screen should show those instead.

## What Changes

- **Remove every fixed prompt** in `frontend/src/chat/ChatPane.tsx`: the `generic` list and the post-samples "Try the sample returns policy" (`sampleConfig`). The `samples` prop that only selected `sampleConfig` is removed where this orphans it (`ChatPane`, `ScopedChat`, `AppShell`).
- **`getStarterQuestions(scope)`** in a new `frontend/src/chat/starterQuestions.ts`: `GET /starter-questions` with one `scope` param per collection id; resolves to `[]` on any failure (no error shown).
- **`useStarterQuestions(scope, { empty, hasDocuments })`**: fetches on mount and on scope change while the chat is empty; a bounded retry for the first-run moment (design.md); ignores a response for a scope that is no longer current.
- **Welcome screen**: the questions become the thread's suggestions, question as the title and document title as the muted description, so the existing `ThreadSuggestionItem` renders the caption. None when the list is empty. Clicking sends the question through the adapter, which carries the chat's current scope (the scope the questions were fetched for).
- **Spec**: `chat-ui` "Empty-state welcome and suggestions" is modified: no "at least one suggested question"; server questions per scope; nothing when there are none.

## Confirmed Low-Risk

Frontend only. It reads an existing endpoint and changes no retrieval, prompt, model, API contract or persistence. Answer quality: No (it shows questions; it does not change how any is answered).

## Impact

- `frontend/src/chat/ChatPane.tsx`, `ScopedChat.tsx`, new `starterQuestions.ts` and `useStarterQuestions.ts`, `frontend/src/shell/AppShell.tsx`
- Tests alongside each; `shell/a11y.test.tsx` if the suggestion markup changes
- `docs/guides/frontend-development-guide.md` (where the welcome suggestions come from)
