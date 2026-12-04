Issue: #75

## Why

Each page lays out its own margins and heading, so moving between Unanswered, Documents and Connectors shifts the title and content.

## What Changes

- New `shell/PageHeader.tsx`: the Unanswered page's header (full-width bar with a bottom border, `px-4 md:px-10 pt-7 pb-5`, `h1` at `text-[22px] font-semibold tracking-tight`, optional one-line description, optional action slot on the right), and a `PageBody` wrapper with the content padding (`px-4 md:px-10 pt-6 pb-10`).
- Unanswered, Documents and Connectors use them. Content keeps each page's current maximum width (`44rem` for Documents, `6xl` for Connectors) but is left-aligned instead of centred, so every page shares the same left edge without stretching tables and cards on wide windows.
- Documents gains the description "N documents. Plumbline answers only from these."
- Unchanged: the chat header (a conversation, not a content page) and the first-run screen (a centred empty state).
- Frontend guide §6 gets one line on the page layout.

## Confirmed Low-Risk

Layout and one copy line in three pages, plus a guide line; no API, data, retrieval or behaviour change.

## Impact

`frontend/src/shell/PageHeader.tsx` (new) and its test; `frontend/src/unanswered/UnansweredPage.tsx`, `frontend/src/documents/DocumentsPage.tsx`, `frontend/src/connectors/ConnectorsPage.tsx` and their tests; `docs/guides/frontend-development-guide.md` §6.
