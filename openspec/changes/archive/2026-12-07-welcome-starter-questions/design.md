## Bounded retry while the chat is empty

**Why.** The starter-questions job runs after the upload or "Try the sample documents" returns. Right then the person is on an empty chat, the first-run moment, and the endpoint still returns `[]`. Fetching only on mount and on scope change would show nothing until they happen to start a new chat. Open-ended polling would keep timers running for chats that never get questions (a collection whose documents had none pass the check).

**Rule.**

- Retry only while all hold: the chat has no message, `documentCount > 0`, and the last response for the current scope was `[]`.
- Refetch at about 10 s, 30 s and 60 s after that empty response, then stop.
- Stop at once when questions arrive, the chat gets its first message, the scope changes (the new scope fetches normally and starts its own schedule if empty), or the component unmounts.
- No timers left behind: every timeout is cleared in the effect's cleanup; a test unmounts mid-schedule and asserts no further fetch with fake timers.
- A failed request counts as empty for display and does not extend the schedule.

```ts
const RETRY_MS = [10_000, 30_000, 60_000] // cumulative delays from the first empty response
```

**Alternative.** Polling `GET /jobs/{id}`: the frontend does not know the job id (upload responses do not return it), and adding it would change #144's contract.

## Stale responses

Each fetch records the scope it was made for; a response is applied only if that scope is still current. This keeps a slow response for "All documents" from replacing a collection's questions after a switch.

## Rendering

The thread's `config.suggestions` becomes the fetched list (`title` = question, `description`/label = document title, `prompt` = question). **Verified in task 1.2** (`chat/starter-suggestions.dom.test.tsx`, with the installed `@assistant-ui/react`): `AssistantRuntimeProvider` re-reads `config.suggestions` when `config` changes after mount; a scope switch that changes the list replaces the shown suggestions, and an empty list removes them. So `ChatPane` builds `config` with `useMemo` from the list; no context fallback is needed.

## Scope on click

The adapter is rebuilt when the scope changes (`useMemo([conversation, scope])`), and suggestions are replaced on the same change, so a visible suggestion always belongs to the adapter's scope.
