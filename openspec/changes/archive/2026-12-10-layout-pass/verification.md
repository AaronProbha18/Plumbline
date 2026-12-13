## Checks Run

Run in this session, from `D:\PROJECTS\plumbline-210\frontend`, at HEAD `d0b6fc6`. The two missing scenario tests were added afterwards in `e009d95`; the 60 s run there was 68 files, 585 tests, all passing.

| Command | Result |
| --- | --- |
| `npm run lint` | pass |
| `npm run build` (tsc + vite) | pass |
| `npm test` (default 5 s timeout), run 1 | FAIL: 6 tests timed out at 5 s; the last shown was `unanswered.dom.test.tsx` "a Marked wrong question asks for a reason" |
| `npm test` (default 5 s timeout), run 2 | FAIL: 1 timed out, `chat/new-chat.dom.test.tsx` "New chat empties the thread"; 582 of 583 passed |
| `npx vitest run --testTimeout=60000` | pass: 67 files, 583 tests |
| `openspec validate layout-pass` | valid |
| `python scripts/check_links.py` | links ok (475 files) |

The default-timeout failures are timeouts, not assertion failures, and a different test fails each run. About 10 node processes from other worktrees (208, 212, 213) were running on the same machine. Local default-timeout runs are flaky under concurrent load (other worktrees); the CI run is the pass of record: https://github.com/AaronProbha18/Plumbline/actions/runs/48534586966 at `e009d95` (backend, frontend, pre-commit, docker, openspec, docs all pass at the default timeout).

Not run: any browser check (REVIEW.md asks for light and dark). Not applicable: eval (not answer-quality-change), drift check (not db-change).

## Scenario coverage

| Scenario | Test | Note |
| --- | --- | --- |
| app-shell: Narrow window | `AppShell.test.tsx` "below md the bar holds the app name beside the menu button, never the button alone" | markup contract only; 360 px not rendered |
| app-shell: Collapse persists | `shell/collapse.dom.test.tsx` "Collapse persists: collapsing the sidebar and reloading leaves it collapsed to icons" | added in `e009d95`; drives the real `useCollapsed()` localStorage path |
| chat-ui: Copy an answer | `thread.aui.test.tsx` "offers Copy and Regenerate on a completed answer" | button present only; the clipboard action is not exercised here |
| chat-ui: Regenerate an answer | same test | same note |
| chat-ui: Actions on every answer | `thread.aui.test.tsx` "shows Copy, Regenerate and feedback on every completed answer, not only the last" | two answers; no hover state exists to test |
| chat-ui: Duplicate upload feedback | `documents.dom.test.tsx` "an already-indexed file says it is already indexed, from the drop strip and from the Upload button" | added in `e009d95`; the button path drives the hidden input with `user.upload`, its click wiring is covered by the Tab+Enter test |
| chat-ui: Unsupported file feedback | `documents.dom.test.tsx` ("... wasn't added. Plumbline reads ...") | covered |
| chat-ui: Drop an accepted file | `documents.dom.test.tsx` "dropping a file on the strip uploads it like the picker does" | covered |
| chat-ui: Drop a rejected file type | `documents.dom.test.tsx` "dropping a rejected type shows exactly the error the picker shows ..." | covered |
| saved-conversations: No conversations | `Sidebar.test.tsx` "is hidden when there are no chats ..." | covered |
| saved-conversations: Accessible list | `ChatList.test.tsx` aria-current tests, `shell/a11y.test.tsx` | covered |
| saved-conversations: Row actions are reachable | `ChatList.test.tsx` "shows Rename and Delete only on hover or keyboard focus, and always on touch screens" | pre-existing behaviour and test; no code change was needed for 1.2 visibility |

## Confirms

- All 9 tasks are done and each has its test. Diff outside tests is about 183 lines, under the 400-line split point.
- Pre-existing, so only pinned: chat-row action visibility (1.2), sidebar group labels on the type scale (1.1), collection chips (2.2), the 0.80 tick and eval command on connector cards (4.1).
- No retrieval, prompt, API, persistence or auth change.

## Deviation

- 3.2: the success colour is not used for "Still not answered" (approved change); tasks.md and the proposal say so.
- 2.1: the strip became a real drop target; the drop scenarios were added to the chat-ui delta, not document-management, because the upload requirement lives in chat-ui.
- Tests changed on purpose: the second uploader is gone, so the old focus contract ("keeps the upload input keyboard-reachable with a visible focus style", the label-wrapper regex, `a11y.test.tsx` file-input focus rule) has no target. Tab+Enter on the header Upload button and the drop tests replace it. The native `<select>` mapping test in `UnansweredPage.test.tsx` is replaced by combobox tests (options, requests for 7 days and All time, keyboard).
- UNVERIFIED, owner's browser check: 360 px mobile bar, drop strip with a real drag, select popup, tick ring over a passing bar, no empty gap on Unanswered.

## Verdict

PASS. Every scenario has a test, and CI passes at the default timeout. Still open for the owner: the browser check listed under Deviation.
