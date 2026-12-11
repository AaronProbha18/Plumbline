# Frontend development guide

Rules for the chat UI in `frontend/`, for people and AI agents alike.
Every rule describes how the code already works. The frontend is small on
purpose: it renders what the backend decides, and owns no answer logic.
Start with [the architecture overview](../architecture/overview.md); the
backend side of the `/chat` contract is in the
[backend guide](backend-development-guide.md#2-api-conventions).

## Contents

1. [Code organisation](#1-code-organisation)
2. [The chat runtime](#2-the-chat-runtime)
3. [Calling the API](#3-calling-the-api)
4. [Components](#4-components)
5. [Accessibility](#5-accessibility)
6. [Styling](#6-styling)
7. [Testing](#7-testing)
8. [Tooling](#8-tooling)
9. [Quick reference](#9-quick-reference)
10. [Toasts](#10-toasts)

## 1. Code organisation

**1.1 One folder per feature**, holding network code apart from components:

```text
src/
  App.tsx              wiring only: route, collapse state, documents, saved chats, which chat the pane shows
  shell/  route.ts     useRoute(), navigate(): pages over the History API
          collapsed.ts sidebar collapse, kept in localStorage
          chatTarget.ts   what the chat pane shows: syncTarget, newChat, adopt
          Sidebar.tsx  navigation: the logo link (a new chat), New chat, the Chats section, Documents, Unanswered (count), Connectors and quality, Settings, the Model card, docs link
          health.ts    the chat model id from `/health` and `useModelStatus` (`GET /models/chat/status`: on load, every 60 s, `recheck` with `refresh=true`) and `useEmbeddingStatus` (`GET /models/embeddings/status`: on load and when the document count changes; null on failure, so no banner)
          SidebarDrawer.tsx  menu button + the sidebar as a drawer below md
          AppShell.tsx layout and page switch
  chat/   sse.ts       SSE parser
          adapter.ts   assistant-ui adapter for POST /chat (createChatAdapter)
          restore.ts   saved turns -> initial thread messages
          ChatHeader.tsx  conversation title and "Searching all N documents"
          (the embedding mismatch is a warning toast shown by `shell/AppShell.tsx`; while the status is `mismatch` the sidebar's model card also shows an "Embeddings don't match" button that shows it again; chat stays usable)
          ScopedChat.tsx  header plus chat; owns the chat's scope, remounted per chat
          ScopeMenu.tsx   header menu: All documents / Selected collections with counts
          ScopeChip.tsx   composer chip naming the scope; nothing for All documents
          ScopeNote.tsx   "Searched: <names>" under scoped answers; "Search all documents instead" on a scoped refusal or empty scope
          ChatPane.tsx runtime, welcome suggestions and Thread
          starterQuestions.ts   GET /starter-questions for a scope; `[]` on any failure
          useStarterQuestions.ts  fetch per scope while empty, bounded retry
          Citations.tsx
          AddedToUnanswered.tsx  "Added to Unanswered" link under a recorded refusal
          FirstRun.tsx first-run screen: upload link, "Try the sample documents" (trySamples)
  conversations/ api.ts   GET, PATCH, DELETE /conversations: list, get, rename, delete
          useConversations.ts  the sidebar list: fetched on mount and after refresh, a rename or a delete
          useConversation.ts   one saved chat for the page that opens it: loading, found, not-found, error
          ChatList.tsx         the sidebar Chats section: a bubble icon and link per chat; Rename and Delete show on hover or focus (always on touch); inline rename and delete confirm; a failed load shows "Couldn't load chats." with Try again
          saveAction.ts        what Save does with an entered title
  upload/ api.ts       POST /documents -> user-facing outcome
  documents/ api.ts    GET /documents (each with its `collections`), DELETE /documents/{id}, POST /documents/samples
          useDocuments.ts    list, `loaded`, refresh and delete, shared by page and sidebar count; trySamples
          pageLogic.ts       title search, type filter, upload-then-refresh, count per connector
          DocumentList.tsx   rows: title, type, date, collection chips, Collections menu, delete button
          DocumentsPage.tsx  collections panel, upload (into the selected collection), search, type filter, list, delete confirm
  collections/ api.ts  GET, POST, PATCH, DELETE /collections; PUT, DELETE /collections/{id}/documents/{document_id}
          useCollections.ts  the collections with counts: fetched on mount and after refresh
          CollectionsPanel.tsx  All documents, each collection with its count, Unsorted; the current one is `aria-current` and announced; selecting filters the list on the client
          CollectionActions.tsx New, Rename and Delete (alert dialog) for the selected collection; 409 and 422 shown inline
          Icon.tsx           the shared 16px stroke icons (doc, folder, upload, trash, search, more), aria-hidden
          RowMenu.tsx        a row's Collections menu: a checkbox per collection and "New collection"
          NewCollectionDialog.tsx  names a collection from a row menu and adds the document to it
  connectors/ api.ts   GET /connectors
          useConnectors.ts   the loaded connectors, fetched when the page shows
          ConnectorCard.tsx  one connector: subtitle, status pill, metric bars, last-checked footer
          ConnectorsPage.tsx title, intro, 0.80 explainer, card grid, Build your own card;
                             joins /connectors, /quality and /documents by connector name
  unanswered/ api.ts   GET /unanswered?days= (items plus open/dismissed counts), POST /unanswered/recheck-all, GET /jobs/{id}
          useRecheckAllJob.ts   Re-check all as a server job: starts it, polls every second (a failed poll is retried after 1 s, 2 s, then 4 s; the fourth failure in a row stops with "Re-check all stopped. Try again."; a 404 for a stored id drops it quietly, the job row being gone), keeps the job id in sessionStorage, stops polling on unmount, resumes a stored id on mount
          useUnanswered.ts   the refused and wrong-marked groups for a range: fetched on mount, on a range change and after refresh
          UnansweredPage.tsx title, Date range select, rows (question, Asked N times, last date, reason text, Add a document link, dismissal date and asks since on dismissed rows), Open/Dismissed tabs with counts, empty state
  settings/ api.ts     POST /data/delete-everything (`deleteEverything`, `CONFIRM_PHRASE`)
          SettingsPage.tsx   the "Your data" section: danger card with the deleted and kept lists, "Also delete documents", the candidates-file line
          DeleteEverything.tsx  the button and its alert dialog: type `delete everything` to enable it; Escape or Cancel sends nothing; a failure shows a generic message
  quality/ api.ts      GET /quality
          useQuality.ts      the latest eval result, fetched once in App and passed to the Connectors page
  components/
    assistant-ui/elements/  vendored kit: thread.aui.tsx, markdown-text.tsx,
                            tooltip-icon-button.tsx (ADR 0003)
    ui/                     vendored shadcn: button.tsx, tooltip.tsx (the shared tooltip, §5)
  lib/utils.ts              vendored `cn` helper
  hooks/                    vendored hooks (use-copy-to-clipboard.ts)
```

Vendored files are imported through the `@/` alias (`@/components/...`),
set in both tsconfigs and `vite.config.ts`.

**1.2 File names must differ by more than case.** A file `upload.ts` beside
a component `Upload.tsx` would collide on Windows and macOS, whose
filesystems ignore case, and TypeScript then can't tell which file
`./upload` means. That's why a feature's network code is `api.ts`.

**1.3 Tests sit next to the code they test** (`sse.test.ts` beside
`sse.ts`).

**1.4 Pages are URLs under `/app/`.** The chat is at `/`, a saved chat at
`/app/chats/{id}` (`chatIdFor` reads the id; `replace(path)` changes the URL
without a history entry), Documents at `/app/documents`, Connectors at
`/app/connectors`, Unanswered at `/app/unanswered` and Settings at `/app/settings`. A client page never reuses an API path (`/documents`,
`/connectors`, `/conversations` and `/unanswered` are the API), so the prefix can't collide with a route. Routing is the built-in
`shell/route.ts`: `useRoute()` reads the path and `navigate(path)` pushes
history; back and forward work through `popstate`. There is no router
library, and one comes when pages need nested routes or loaders. Sidebar
links are real `<a href>` elements, and only a plain left-click is handled
(`isPlainClick`), so middle-click and copy-link keep working. In
production the backend serves `index.html` for `GET /app/{path}` when
`PLUMBLINE_UI_DIR` is set, so a reload or a shared page link works; paths
outside `/app/` keep their API behaviour. *Enforced by*
`backend/tests/test_ui_mount.py`.

## 2. The chat runtime

**2.1 assistant-ui local runtime plus our own adapter.** The adapter is the
**only** code that knows the `/chat` wire format (design D8):

```tsx
// ✅ chat/ChatPane.tsx
  const runtime = useLocalRuntime(adapter, { initialMessages })
```

The runtime lives in `ChatPane`. `AppShell` keeps `ChatPane` mounted but
`hidden` while another page shows, so the conversation survives
navigation.

**What the pane shows** is the `Target` in `App.tsx` (`shell/chatTarget.ts`):
a `key`, the saved chat's `id` and whether it was `adopted`. A new `key`
remounts the pane. `syncTarget` follows the URL, but only while the chat page
is open, so a visit to Documents does not reset the chat. `newChat` gives an
empty thread, and the sidebar list keeps the previous chat.
`useConversation` loads a saved chat (`/app/chats/{id}`) and `AppShell` mounts
it with its `turns`; `initialMessages` is read on mount only, which is why
switching chats means a new `key`. After the first `done` of a new chat,
`adopt` records the id under the same `key`, so the live thread stays while
the URL is replaced with `/app/chats/{id}` and the list refreshes.
`createChatAdapter(conversation)` sends the `conversation_id` it holds and
learns it from `done`; the `onConversation` callback is captured when the
pane mounts.

**Scope.** `ScopedChat` holds the chat's scope (`null` is All documents),
starting from the saved conversation's `scope` and remounted with the chat's
`key`. `createChatAdapter(conversation, scope)` sends the `col_` ids and omits
`scope` for `null` or `[]`; the adapter turns a `scope_empty` event into a
message with `custom.scopeEmpty`. `ScopeNote` re-asks a refused question as a
new turn with `runConfig.custom.searchAll`, which sends All documents for that
request only; the chat's own scope is unchanged.

On the chat page, `AppShell` shows nothing until `useDocuments` reports
`loaded`, so there is no first-run flash. It then shows `FirstRun` when the
list is empty and loaded without an error, and the chat otherwise. `ChatPane`
stays mounted but hidden while `FirstRun` shows, so deleting every document
does not lose the conversation.

**2.2 Citations travel in `metadata.custom`**, not in assistant-ui
`source` parts. Those can't carry a locator or the quoted text (finding
from the 2.1 spike).

```ts
// ✅ chat/adapter.ts
      yield { content: [{ type: 'text', text }], metadata: { custom: { citations, abstained } } }
```

The `done` event's `answer_id` arrives in a last update as
`metadata.custom.answerId`; it is absent on the error path, which is how the
feedback controls know not to appear.

A restored answer (`chat/restore.ts`) carries the same `metadata.custom`, so
its citations and feedback controls render through the same components. Saved
citations keep `id` and the quoted `text` along with `document_id`, `title` and
`locator`, and carry `indexed`, so a restored citation with text expands like a
live one. `id` and `text` are `null` for answers saved before passages were
kept, and `text` is `null` once its document is deleted; `Citations` then shows
a card with nothing to expand, and adds "Source no longer indexed" when
`indexed` is false.

**Chips and cards.** The rule is decided per message by `citationView`
(`chat/citationView.ts`), which `AssistantMessage` provides through
`CitationContext`. If any citation has an `id` (`id != null`, as restore sends
`null`), `remarkCitationChips` turns each `[cN]` that matches a citation into a
numbered chip (numbers by first use. Once the answer is complete they are counted in the same pass, so a marker in code claims none; while it streams a plain scan counts it instead, to avoid a markdown parse per token, so a number can shift once at completion; the link carries `data-citation`, the source title and locator, and a plain `#source-` link is not a chip) linking to `#source-<message id>-<n>`, and
a marker with no match stays plain text. If none has an `id`, the markers are
removed and the cards show title and locator only, without a number. A card is a
`<button aria-expanded>` when it has a passage, and a plain row otherwise. Activating a chip doesn't navigate (the app routes by URL): it opens its
card, focuses it and scrolls it into view (`CitationChip`).

**2.3 Failures throw**, so assistant-ui marks the message as failed rather
than showing partial text:

```ts
// ✅ chat/adapter.ts
    if (!response.ok || !response.body) throw new Error(`chat request failed (${response.status})`)
      } else if (event === 'error') throw new Error(data.message)
```

**2.4 The wire format changes in one PR with the backend.**
`backend/src/plumbline/api/app.py` produces it and `chat/adapter.ts`
consumes it.

**2.5 Parse only complete SSE blocks.** An event can arrive split across
network chunks:

```ts
// ✅ chat/sse.ts
    while ((end = buffer.indexOf('\n\n')) >= 0) {
```

**2.6 Welcome suggestions are an `AuiConfig` scope** on the provider, not
markup. They are the starter questions the server stored for the chat's
scope (`GET /starter-questions`, up to three), not fixed prompts:

```tsx
// ✅ chat/ChatPane.tsx
    <AssistantRuntimeProvider runtime={runtime} config={config}>
```

`useStarterQuestions` fetches them while the thread is empty and on every scope
change, ignores a response for a scope that is no longer current, and shows none
when the list is empty or the request fails. Right after an upload the list is
still empty while the job runs, so an empty chat with documents refetches at
about 10, 30 and 60 seconds, then stops. They render as a labelled group
("Questions from your documents", or from the scope's collection names), the
question on its own line and its document's title on a muted second line; each
row is a button named "Ask: <question> (from <document>)". A click sends it
with the scope it was shown for.

## 3. Calling the API

**3.1 Relative paths only** (`/chat`, `/documents`). In Docker, FastAPI
serves the UI on the same origin. In dev, Vite proxies to the backend,
which you can point elsewhere with `VITE_BACKEND`. Vite serves
`index.html` for page URLs like `/app/documents` itself, so they need no
proxy entry. A new API route that the UI calls needs a proxy entry; a new
UI page does not (rule 1.4):

```ts
// ✅ vite.config.ts
const backend = process.env.VITE_BACKEND ?? 'http://localhost:8000'
```

**3.2 Map every status to a user-facing outcome, and never show the
server's text.** The backend's `detail` can hold internals (a parser message,
model names, paths), so a toast is built from the status alone. For
`POST /documents`: 201 is indexed; **200 is a file that was already indexed**
("'x' is already indexed", an info toast; a duplicate is not a 409); 415 is an
unsupported type ("'x' isn't a PDF or Word file", with the accepted types from
`GET /connectors`); 422 is an unreadable file ("Couldn't read 'x'"); a 409 whose
body has `code: embedding_model_mismatch` (the documents were indexed with
another embedding model) says the model differs and points at the chat warning,
which names both models. Match on `code`, never on the message text; a 409
without it, a 5xx and a network error are the generic "Couldn't upload 'x'"
with Try again. Never show 5xx details:

```ts
// ✅ upload/api.ts
    default:
      return { kind: 'error', message: 'Upload failed. Try again.' }
```

## 4. Components

**4.1 The assistant-ui styled kit, vendored and trimmed**
([ADR 0003](../adr/0003-styled-chat-kit.md)). The kit is shadcn registry
items (`base-nova` style on Base UI), copied into `src/components/`. The
copies are ours: edit them directly. `thread.aui.tsx` is trimmed to what
the `/chat` stream can produce, so there is no attachment, tool, reasoning,
voice, branch or edit UI:

```tsx
// ✅ components/assistant-ui/elements/thread.aui.tsx
// Vendored from the assistant-ui registry (base-nova `thread`) and trimmed to
```

Feedback is the exception to "kit parts only": the thumbs controls are
our own `feedback/FeedbackControls.tsx`, built from the kit's buttons and
placed in the assistant action bar, because the kit's feedback adapter
can't carry a reason or report a failed save (ADR 0003 amendment).

To add a kit part, save its registry item (`npx assistant-ui@<version> add
<item>`, or the JSON from `https://r.assistant-ui.com/...` in a browser
where the CLI can't reach it), copy each file's `content` to the path the
CLI would use, and trim it the same way. `components.json` records the
shadcn config the CLI expects.

**4.2 Native elements first.** A `<button aria-expanded>` for an expandable
source card, and a
real `<input type="file">` inside a `<label>`. Both are keyboard-operable
and announced by screen readers with no custom code.

**4.3 Render from data; avoid local state.** `Citations` renders nothing
for an empty list, so abstentions show no sources without a special case:

```tsx
// ✅ chat/Citations.tsx
  if (citations.length === 0) return null
```

## 5. Accessibility

- **Every control has an accessible name:** the question box via
  `aria-label` ("Ask a question about your documents"), the file input via
  its `aria-label` (it is never shown; the header Upload button opens it), icon buttons via `aria-label` or the hidden tooltip text
  ("Send message", "Stop generating", "Copy", "Regenerate", "Scroll to
  bottom"), suggestions via their text, each chip via its
  `aria-label` ("Source N"), and each expandable source card via its text. *Checked by* `src/App.test.tsx` and
  `components/assistant-ui/elements/thread.aui.test.tsx`.
- **The sidebar:** a `<nav aria-label="Main">`. The current page is `aria-current="page"` on its link. Documents is a real link whose text includes the count ("Documents (n)"). Unanswered is a real link to `/app/unanswered` whose text includes the number of groups in the last 30 days that are not dismissed ("Unanswered (n)"); `App` refreshes it through the adapter's `onAnswer`, which fires after every answer or refusal, and the Unanswered page calls the same refresh after a dismiss or restore. "Connectors and quality" is a real link to `/app/connectors`, marked current there. The Model card above the docs link shows the chat model id and its checked status in words (Checking, Active or Unavailable), never colour alone; the reason is in a tooltip (no native `title`) and in its accessible name, and no UI text says "Configured". `App` re-checks it with `refresh=true` when a chat answer ends in an `error` event. There is no Quality item, no Insights group and no quality state in the sidebar. Collapsed to icons, every item keeps its name as `sr-only` text, and the collapse button is "Collapse sidebar" or "Expand sidebar" with `aria-expanded`. Below `md` a bar holds a button named "Open menu" and the app name, and the button opens the sidebar as a drawer, with base-ui's focus trap and Escape; no bar holds the button alone. *Checked by* `shell/Sidebar.test.tsx`, `shell/SidebarDrawer.test.tsx`, `shell/AppShell.test.tsx` and `shell/health.dom.test.tsx`.
- **The Collections panel and row menus:** the panel is a `nav` named Collections whose buttons are named `<name>, <n> documents` and carry `aria-current` on the selected one, with a `role="status"` line "Showing <name>"; each row has chips in a list named `Collections of <title>` and a `Collections for <title>` menu button (Base UI menu: Enter opens, arrows move, Space toggles a checkbox). *Checked by* `collections/collections.dom.test.tsx`, `collections/rows.dom.test.tsx` and `documents/documents.dom.test.tsx`.
- **The Documents page:** one upload entry: the header Upload button (a native button, the keyboard path) opens a single hidden file input, and a compact dashed strip takes dropped files (a pointer shortcut, no second picker); the file input and the Search box each have an accessible name, the type filter is a `Filter by type` group of `aria-pressed` buttons, each delete button is named `Delete <title>`, deleting asks for confirmation in an alert dialog, and loading, empty and "Uploading…" states appear in a `role="status"` region, a failed load of the documents or the collections is a line with a Try again button, and results and action failures are toasts (§10). *Checked by* `documents/DocumentList.test.tsx` and `documents/DocumentsPage.test.tsx`.
- **The Connectors page:** each connector is a card (`<section>` named by the connector). Passes, Below bar and Not measured are words next to an `aria-hidden` icon, never colour alone; the metric bars are `aria-hidden` and the number is text; a configuration mismatch ("This result is not current") and the loading and empty text are `role="status"`; a load failure is the same line ("Couldn't load connectors.") with a Try again button. The two external links ("How it's measured", "Connector guide") are real `<a>` elements with a visible focus ring and `rel="noreferrer"`, and the "Build your own" card appears only once the page has loaded. *Checked by* `connectors/ConnectorCard.test.tsx`, `connectors/ConnectorsPage.test.tsx`, `shell/Sidebar.test.tsx` and `shell/a11y.test.tsx`.
- **The first-run screen:** one `<h1>`; Upload documents is a real link to `/app/documents` (plain click only is handled, as in the sidebar); Try the sample documents is a native button, disabled while it runs; a failure is an error toast with a generic message and Try again. *Checked by* `chat/FirstRun.test.tsx` and `shell/a11y.test.tsx`.
- **Feedback controls:** "Good answer" and "Bad answer" are named buttons
  with `aria-pressed`; the thumbs-down form is a native `<fieldset>` with a
  `<legend>`, radio inputs and a labelled textarea; the outcome
  ("Feedback sent" or a generic failure with Try again) is a toast.
  *Checked by* `feedback/FeedbackControls.test.tsx` and
  `components/assistant-ui/elements/thread.aui.test.tsx`.
- **The Unanswered page:** the Date range is a base-ui `Select` (a combobox with a listbox of the four ranges, keyboard and typeahead built in), not a native `<select>`, named by an `sr-only` label and its own `aria-label` (a visible one is not needed because the options say what they are); the status lines above the list take no room while empty (`empty:-mb-4`); each row's reason is text ("Not in your documents", "Marked wrong: wrong source"), never colour alone; each Add a document link is a real `<a href="/app/documents">` named with its question (plain click only is handled); each row has a Dismiss button named `Dismiss: <question>`; on a Marked wrong row it opens a modal dialog (base-ui `Dialog`, with its focus trap and Escape) holding a labelled form: a native `<fieldset>` of radios for the required reason with Fixed preselected, and an optional note. Focus moves to the first radio and Cancel returns it to Dismiss; a refused row dismisses at once, and either way a toast offers Undo for 10 seconds; an Open / Dismissed pair of `aria-pressed` buttons in a `<nav aria-label="Filter questions">` switches the list, and on Dismissed each row has a Restore button named `Restore: <question>` and its reason as text ("Reason: Fixed"); the empty state is text; a failed load is a line with a Try again button, and a dismiss or restore failure is an error toast with Try again; Re-check all starts one server job and its progress ("Re-checking 2 of 5") is announced in the polite live region, in `text-foreground`, a pair the contrast test measures, while its summary ("Re-checked 5 questions", detail "3 now answered, 1 failed.") is an info toast with View and "Re-check all stopped" (a 404 for the job, or the fourth failed poll in a row) is an error toast with Try again; each failed row shows its error state, and leaving the page stops polling, not the job. *Checked by* `unanswered/UnansweredPage.test.tsx`, `unanswered/unanswered.dom.test.tsx`, `unanswered/useRecheckAllJob.dom.test.tsx` and `shell/a11y.test.tsx`.
- **"Added to Unanswered":** a real `<a href="/app/unanswered">` under a refusal, shown only once the refusal is recorded (it has an `answerId`); plain click only is handled. *Checked by* `chat/AddedToUnanswered.test.tsx` and `components/assistant-ui/elements/thread.aui.test.tsx`.
- **Tooltips use the one shared component, never a native `title=`.**
  `components/ui/tooltip.tsx` (Base UI) has one `TooltipProvider` at the app
  root (`main.tsx`): a 500 ms delay on the first hover, then no delay to a
  neighbouring trigger (Base UI's group, within its 400 ms `timeout`). The popup is the
  `--tooltip` and `--tooltip-foreground` tokens. Do not add a
  provider or a delay of your own. A tooltip opens on hover and keyboard
  focus, closes on Esc, blur and pointer leave, and does not open on touch.
  A `title=` attribute is never reached by the keyboard and looks different,
  so no rendered element has one. Which helper to use:
  - **An icon-only button** gets `WithTooltip` (or the kit's `TooltipIconButton`),
    with the same words as its `aria-label`; the `aria-label` stays its name.
    A tooltip may only describe: anything essential is also visible text or in the name.
  - **Text cut off with an ellipsis or line clamp** gets `CutOffTooltip` with the full text.
    It opens only when the text is cut off, measured when it would open. Put it on the
    focusable element (the link, not the text inside it).
  - **A disabled control with a reason** gets `DisabledReason`: a disabled button gets
    no hover or focus, so the tooltip sits on a focusable wrapper that says why
    ("Type a question to send", "No open questions"). Do not use it for a control
    that is disabled for no reason a person can act on.
  - A switch (`role="switch"`) may name the action in its tooltip ("Switch to dark theme")
    while its name stays "Dark theme".

  *Checked by* `tooltip-guards.dom.test.tsx`: it renders the views listed in its
  `views` array and fails when an icon-only `<button>` there has no tooltip
  matching its name (its `aria-label`, or the sr-only text of `TooltipIconButton`),
  or when any rendered element has a `title` attribute. It cannot see a button no
  listed view renders: add a view when you add an icon-only button. The 11 views:
  - the sidebar, expanded
  - the sidebar, collapsed
  - the menu button
  - a chat row
  - a chat row being renamed
  - a document row
  - the collections menu
  - a toast
  - the chat header
  - a new chat
  - a saved chat with an answer

  The call sites are in `tooltips.dom.test.tsx` and the timing, hand-off and
  touch rules in `components/ui/tooltip.dom.test.tsx`.
- **Settings and Delete everything:** Settings is a real link in the sidebar above the Model card (`aria-current` there). The page has one `h1`, a "Your data" region, the deleted and kept lists as `<ul>`s under headings, and a labelled "Also delete documents" checkbox. Delete everything opens a base-ui alert dialog: focus starts in the labelled text field, the confirm button is disabled until the field equals `delete everything` exactly, Escape and Cancel close it with nothing sent, and a failure is a `role="status"` line with generic text inside the dialog (allowlisted in `toast/statusGuard.test.ts`, like the other dialog fields). After a success the app opens an empty new chat and shows a success toast ("Deleted your history", or "Deleted your history and documents"). *Checked by* `settings/settings.dom.test.tsx`, `settings/delete-everything.dom.test.tsx`, `shell/Sidebar.test.tsx` and `shell/a11y.test.tsx`.
- **Async results are announced:** the upload result and every other result
  is a toast (§10), whose region is a labelled landmark (F6 moves to it).
- **Focus is always visible:** controls use `focus-visible:` outline or
  ring utilities (the kit's buttons have them built in).
- **Keyboard-only use works:** ask, stop, copy, regenerate and open a source
  in the chat, and upload on the Documents page, without a mouse. Check this
  by hand whenever you add a control.

## 6. Styling

- **Tailwind CSS v4** (`@tailwindcss/vite`). `src/index.css` holds the
  imports, the tokens, the `@theme inline` mapping and the base layer, not
  component rules; components style themselves with utility classes.
- **Every colour is a token**: the board's "Theme" palette as hex values on
  `:root`, redefined on `:root[data-theme="dark"]`. `@theme inline`
  maps each to a utility (`--color-background: var(--background)`), so
  components use `bg-background`, `text-muted-foreground`, `border-border`,
  and never raw colours or palette classes like `amber-500`. There are no
  colour literals outside the two token blocks.
- **Type sizes are tokens too**: `--text-display` (30px), `title` (24),
  `heading` (18), `lead` (15), `body` (14), `small` (13) and `caption` (12)
  in `@theme inline`, used as `text-title`, `text-small` and so on. Don't
  write `text-[13px]`; `design-tokens.test.ts` fails on any `text-[<n>px]`
  in `src`. The `text-` names are not colours: add a new size name to the
  size filters in that test.
- **Content pages share one layout.** Documents, Connectors and Unanswered
  use `PageHeader` and `PageBody` (`shell/PageHeader.tsx`). The chat and
  first-run screens don't.
- **The theme is a light/dark switch that follows the OS until it is
  used.** `ThemeToggle` (`shell/ThemeToggle.tsx`) sits at the right of
  `ChatHeader` and `PageHeader`, so a new page header gets it by using
  `PageHeader`. With no stored theme the OS scheme shows and is followed. A
  toggle to the OS's own scheme removes `plumbline.theme` from `localStorage`;
  a toggle to the other scheme stores `light` or `dark`
  ([ADR 0006](../adr/0006-theme-switch.md)). An inline script in
  `index.html` sets `data-theme` on `<html>` to `light` or `dark` before first
  paint. `@custom-variant dark` points Tailwind's `dark:` variant at
  `[data-theme=dark]`, so `dark:` utilities and the tokens agree. Don't query
  `prefers-color-scheme` in CSS or add a `.dark` class.
- **The switch stays on the header's first row.** The title takes the spare
  width (`flex-1`) and the scope control or page action wraps to a row of its
  own below `sm`, ordered after the switch. Keep any new header content out of
  the title row's width.- **Each text/background pair meets WCAG AA (≥ 4.5:1) in both themes.**
  An adjusted token carries its measured ratio in a comment. When you add
  or change a token, measure both themes; a default can fail:

```css
/* ✅ index.css */
  --warning-border: #E2C88E; /* 1.48:1 on --warning-muted: a decorative edge, the toast and marker carry text and an icon */
```

- **Non-text parts meet 3:1 in both themes.** The field edge (`--input`) on
  the page and on a surface, and the focus ring (`--ring`) on the page, are
  the `NON_TEXT` group in `design-tokens.test.ts`. Add a part there when a
  new control relies on a colour to be seen.

## 7. Testing

**7.1 Vitest in Node by default; jsdom only per file.** Components are
stateless enough to check as static markup with React's own
`renderToStaticMarkup`:

```tsx
// ✅ chat/Citations.test.tsx
    expect(renderToStaticMarkup(<Citations citations={[]} />)).toBe('')
```

`useLocalRuntime(adapter, { initialMessages })` loads messages after the
first render, so a static render of the thread shows none. Render a
populated thread with `ReadonlyThreadProvider`, or one answer with
`TextMessagePartProvider`:

```tsx
// ✅ components/assistant-ui/elements/markdown-text.test.tsx
    <TextMessagePartProvider text={text} isRunning={false}>
```

`useRoute` renders as `chat` on the server, so page-specific markup is
tested through `AppShell` with an explicit `page`. A component with no
hooks, like `Sidebar`, can be called as a function; walk the element it
returns and call a handler with a fake event (`shell/SidebarDrawer.test.tsx`).
Stub `window` with `vi.stubGlobal` for code that uses the History API
(`shell/route.test.ts`). `AppShell` takes the saved chat's load result as a
prop (`saved`), so its loading, not-found and error screens are static tests too.
A static render cannot show effects, events or focus. Test those in a file
named `*.dom.test.tsx` that starts with `// @vitest-environment jsdom` and uses
Testing Library and `user-event`; every other file stays in Node. Each file
opts in on its own, and `npm test` runs both kinds
(`chat/new-chat.dom.test.tsx`, `documents/documents.dom.test.tsx`,
`shell/drawer-focus.dom.test.tsx`). Three things to know:

- jsdom has no `ResizeObserver`, which the chat thread needs. A test that
  mounts it stubs one with `vi.stubGlobal('ResizeObserver', ...)`.
- `fetch` is stubbed per file and throws on a URL it does not know, so a
  missed endpoint fails the test (see 7.2).
- No stylesheet is loaded in tests, so Tailwind classes have no effect and a
  `md:hidden` element is still present. Assert focus and roles, not CSS
  visibility.

Clean up in `afterEach` (`cleanup()`, `vi.unstubAllGlobals()`, and reset the
URL if the test moved it).

Check these by hand in the running app: a restored thread keeps its
`metadata.custom` after the runtime loads `initialMessages`; the sidebar list
refreshes after a rename or delete; focus moves into the rename input; the
thread's height under the chat header.

A read-only thread can't run or cancel, so Stop, Copy (the clipboard),
Regenerate and scrolling are checked by hand in a browser, and so is the
feedback form (Tab order through Copy, Regenerate, Good, Bad; Enter and
Space; arrow keys across the reasons; Cancel and Send return focus to the
Bad button; focus rings; light and dark themes) and the
Documents page (Tab order, search and type filter, upload outcome, delete
confirm and cancel, focus rings, light and dark themes) and the
Connectors page (Tab reaches the Connectors and quality link, Enter opens
the page, focus rings, light and dark themes) and the first-run screen (Tab
reaches Upload documents then Try the sample documents, focus rings, light
and dark themes; the samples button indexes them, the screen gives way to the
chat with the sample question, and deleting every document brings it back)
and the Unanswered page (Tab reaches the Date range select then each Add a
document link, the select changes the list, focus rings, light and dark
themes) and the shell: New
chat clears a conversation, including while an answer streams; going to
Documents and back leaves the chat unchanged; the drawer opens from the menu
button, closes on Escape, the backdrop and navigation, and returns focus to
the menu button; the collapsed state survives a reload; resizing across
768 px switches between the inline sidebar and the menu button.

**7.2 Network code is tested with a stubbed `fetch`** that returns real
`Response` objects, so status codes and streaming bodies behave as they do
in a browser:

```ts
// ✅ chat/adapter.test.ts
  vi.stubGlobal('fetch', vi.fn(async () => new Response(sse, { status })))
```

**7.3 Test the edges:** SSE events split across chunks, `error` events,
non-200 responses, network failures and HTML escaping all have tests
today. New network or parsing code needs the same.

**7.4 On Windows, run Vitest from an upper-case drive letter** (`D:\…`).
From `d:\…` it loads itself twice, and every suite fails with "failed to
find the current suite".

## 8. Tooling

| Command | What | In CI |
| --- | --- | --- |
| `npm run lint` | oxlint | yes |
| `npm run build` | `tsc -b` typecheck + Vite build | yes |
| `npm test` | Vitest | yes |
| `npm run dev` | dev server on :5173, proxied to the backend | no |

## 9. Quick reference

| Do | Don't |
| --- | --- |
| Keep the `/chat` format inside `chat/adapter.ts` | Parse SSE in components |
| Change the wire format in one PR with the backend | Change only one side |
| Use relative API paths | Hard-code `http://localhost:8000` in `src/` |
| Show generic text for 5xx | Show backend error details to users |
| Use native `<details>`, `<label>`, `<input>` | Build custom widgets for the same thing |
| Give every control a name and a visible focus | Rely on placeholder text as a label |
| Use `WithTooltip`, `CutOffTooltip` and `DisabledReason` from `ui/tooltip.tsx` | Add a native `title=`, or a tooltip provider or delay of your own |
| Use token utilities (`bg-background`, `text-muted-foreground`) | Add colour literals or palette classes (`amber-500`) |
| Keep vendored kit parts trimmed to what `/chat` sends | Add kit parts for features the backend lacks |
| Test with `renderToStaticMarkup` and stubbed `fetch` | Add jsdom for markup checks |
| Name files so they differ by more than case | Put `upload.ts` next to `Upload.tsx` |

## 10. Toasts

**10.1 One hook.** `useToast()` in `toast/useToast.ts` returns a stable
`{ show, update, dismiss }`. One `<Toaster />`, the first child of `AppShell`,
renders them ([ADR 0007](../adr/0007-toasts-and-held-deletes.md)).

```ts
type Variant = 'success' | 'info' | 'warning' | 'error'
type ToastAction = { label: string; onClick: () => void }
type ToastInput = {
  variant: Variant
  title: string            // past tense, names the thing: "Deleted 'Q3 notes'"
  detail?: string          // one line; never raw server text
  mono?: string            // optional monospace line (e.g. a model id)
  actions?: [ToastAction, ToastAction?]
  hold?: boolean           // an undo window: 10 s instead of 3 (set by holdDelete and the Unanswered dismiss)
  key?: string             // same key updates the existing toast (dedupe, counted failures)
  onClose?: () => void
}
function useToast(): { show(t: ToastInput): string; update(id: string, t: Partial<ToastInput>): void; dismiss(id: string): void }

/** Hide now, send after 10 s; Undo cancels; navigation, closing and pagehide send early. */
function holdDelete(opts: { key: string; url: string; hide: () => void; unhide: () => void; title: string; failedTitle: string; onDeleted?: () => void }): void
```

**10.2 Toast or inline.** Use a toast for the result of something the person
did (saved, deleted, copied, uploaded) and for a network or server failure of
any action. Keep a message inline when it belongs to a place on the page:
validation next to its field, loading and empty states, per-row state, the
running progress of Re-check all, and the sidebar marker. A page or list that
cannot load its data is an empty state: show "Couldn't load X." inline with a
Try again button that calls its load function, never a toast. Success and info
close after 3 s, warning and error stay, and `hold: true` makes it 10 s.
A toast that hides by itself shows a thin countdown line that pauses with its timer; closing slides the toast out (no motion under reduced motion). At most 3 show; the oldest is closed. Give a repeatable message a `key`.

**10.3 Deleting with Undo.** Chats and collections use `holdDelete`; the
backend has no restore. A document delete is sent at once with a plain
success toast. A dismissed question is sent at once and its Undo calls
`POST /unanswered/{id}/restore`.

**10.4 The guard.** `toast/statusGuard.test.ts` fails on any hand-made
`role="status"` outside its `ALLOWED` list. To keep a message inline, add its
file to `ALLOWED` with the reason, and say why in the PR.
