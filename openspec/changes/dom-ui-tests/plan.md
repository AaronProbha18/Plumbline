## Task
2.1 GIVEN a chat with an answer WHEN the person activates New chat THEN the thread is empty (fetch stubbed, no live backend).

## Scope
- Guide read: `docs/guides/frontend-development-guide.md` §7.1. Its Node-first default is why this file opts into jsdom: the behaviour needs effects and click events, which static markup can't show.
- One new test file, `frontend/src/chat/new-chat.dom.test.tsx`, with the `// @vitest-environment jsdom` docblock.
- It renders the real `<App />` and stubs `fetch` with `vi.stubGlobal`, routed by URL and method:
  - `GET /documents` returns one synthetic document, so the chat shows instead of the first-run screen.
  - `GET /conversations` returns `[]`.
  - `GET /unanswered` returns `{ items: [] }`.
  - `GET /quality` returns `{ state: 'not_measured', eval_command: 'x' }`.
  - `GET /connectors` is stubbed only if `App` fetches it on load (UNVERIFIED, checked when I run it).
  - `POST /chat` returns an SSE body of `delta` and `done` events, using the format in `chat/sse.ts` (`event: x\ndata: {json}\n\n`). The `done` event carries no `conversation_id`, so the URL stays `/`.
- Flow:
  1. Type a synthetic question and click Send.
  2. Wait for the stubbed answer text.
  3. Click New chat.
  4. Assert the answer and question text are gone and the welcome text "Ask about your documents" shows.
- Data is synthetic only: a fake document title and a fake question and answer.

## Not in scope
- Documents upload/delete (2.2), the drawer focus test (2.3) and the guide rewrite (3.1).
- Any change to `App.tsx`, a shared stub helper or a test-utils module. The stub stays inline until 2.2 shows what is shared.
- jsdom polyfills in config.

## Files
| File | Change |
| --- | --- |
| `frontend/src/chat/new-chat.dom.test.tsx` | new DOM acceptance test |

## Tests
- Spec scenario "New chat empties the thread" (tasks 2.1): the flow above, ending with an empty thread and the welcome text visible.
- The New chat button appears twice in jsdom (desktop sidebar plus the mobile drawer closed). I use `getAllByRole('button', { name: 'New chat' })[0]`, because CSS `hidden md:block` doesn't apply in jsdom.

## Checks to run
- `cd frontend && npx vitest run src/chat/new-chat.dom.test.tsx`
- `cd frontend && npm test`
- `cd frontend && npm run lint`
- `cd frontend && npm run build`

## Risks / Questions
- UNVERIFIED: `@assistant-ui/react` may need browser APIs jsdom lacks (`ResizeObserver`, `scrollTo`, `matchMedia`). If so, I stub the missing ones with `vi.stubGlobal` inside this file and report it. A repo-wide setup file stays out of scope.
- UNVERIFIED: whether `new Response(stream)` in Node's `fetch` stub gives `parseSse` a working `body` under jsdom. If jsdom's globals interfere, I fall back to Node's own `Response`/`TextDecoderStream`.
- `useCollapsed` reads `localStorage`, which jsdom provides. I'll clear it and reset the URL between tests.
- If `App` fetches an endpoint I haven't stubbed, the test fails loudly. The stub throws on unknown URLs rather than answering silently.
