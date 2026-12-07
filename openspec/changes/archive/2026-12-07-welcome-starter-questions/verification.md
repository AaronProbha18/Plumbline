## Checks Run

Run in `D:/PROJECTS/plumbline-147`, branch `feat/147-welcome-starter-questions`, this session.

| Command | Result |
| --- | --- |
| `npm run lint` (frontend/) | clean |
| `npm run build` (frontend/) | built OK |
| `npx tsc -b` (frontend/) | exit 0 (run earlier this session on the final code, before the last test-only commit) |
| `npm test` (frontend/), 2 full runs | both: 484 passed, 1 failed (`new-chat.dom.test.tsx > New chat empties the thread`, `Test timed out in 5000ms`) |
| `npx vitest run src/chat/new-chat.dom.test.tsx` (alone) | passes (1/1, 4.8 s) |
| `python scripts/check_links.py` | links ok (390 files) |
| `openspec validate welcome-starter-questions` | valid |

The `new-chat.dom.test.tsx` timeout is the known load flake **#151** (same file, same
5 s timeout, passes alone, fails in some full runs on this Windows laptop). It touches
no starter-question code. The implementing agent's own full runs earlier passed 485/485
and once showed the same failure. Not diagnosed here, by decision.

After the review fixes (commit `a87fae8`: `?? []` on a body without `questions`, `onIndexed={documents.refresh}`, one new test), re-run: `npm run lint` clean, `npx tsc -b` exit 0, `npm test` **486/486 pass** (this run did not hit #151), `check_links.py` ok (391 files). So full runs on this branch: 2 failed on #151, 1 passed. #151 now has these runs as evidence (comment on #151).

Guard proof (`shell/no-fixed-prompts.dom.test.tsx`): the first version asserted before the suggestions rendered, so it could not have caught a leftover prompt. It now waits for a real starter question to render first. With the old prompt "Summarise the main points of my documents." temporarily added to the suggestions in `ChatPane.tsx`, the test **fails** (`expected ... not to contain 'Summarise'`); reverted, it passes.

Not run: backend checks (no backend change); drift check (no `db-change`, no Alembic
revision); eval (not `answer-quality-change`).

## Confirms

Every spec scenario in `specs/chat-ui/spec.md` has a test:

| Scenario | Test |
| --- | --- |
| Empty thread shows welcome and suggestions | `starter-suggestions.dom.test.tsx` "a starter question is the title, with its document title as the muted caption" |
| Selecting a suggestion sends it | same file, "a click sends the question with the scope it was shown for" (mouse click; keyboard activation is not tested separately, it uses the kit's button) |
| Collection scope | same file, "a collection scope shows only that collection's questions" |
| Switching scope on an empty chat | same file, "switching scope on an empty chat replaces the questions, and switching back restores them" |
| No questions, nothing shown | same file, "a failed request shows no questions and no error"; `starterQuestions.test.ts` `[]` on 500 and rejected fetch; `useStarterQuestions.dom.test.tsx` empty list |
| No fixed prompts | `shell/no-fixed-prompts.dom.test.tsx` (full `<App/>`, sample documents indexed, none of the old prompt strings in the page text; not seen failing against the old code) |
| Questions arrive while the chat is empty | `useStarterQuestions.dom.test.tsx` "refetches at 10 s, 30 s and 60 s...", "stops retrying when questions arrive", "starts the retry schedule when documents appear after an initial fetch without any" |
| Gone after the first message | `starter-suggestions.dom.test.tsx` "no questions once the chat has a message, including after a scope change"; hook test "stops when the chat gets its first message" |

Task 1.5 (manual check with the reference model on the M1) is **pending**: owner-run,
not a merge gate, result to be added here.

## Deviation

- `frontend/vite.config.ts`: added `'/starter-questions': backend` to the dev proxy (not in
  tasks.md; approved, needed for the feature in `npm run dev`).
- `ChatPane` takes `hasDocuments` and runs the hook itself (1.2 passed a list first).
- Pre-existing, not fixed here: `/collections` is absent from the dev proxy. Production is
  unaffected. Impact under `npm run dev` is unconfirmed (dev server not run); likely the
  scope menu shows no collections. Checked: with `npx vite` and no backend, `GET /collections` returns `200 text/html` (Vite's index.html) and `POST /collections` returns 404, while `/documents` and `/starter-questions` return 502 (proxied). Filed as #163.

## Look at it (REVIEW.md frontend)

Done 2026-12-07, with `PLUMBLINE_LLM=ollama:qwen2.5:1.5b` and `ollama:nomic-embed-text` (the Ollama container), a throwaway Postgres container (removed afterwards), only the four synthetic sample documents (`POST /documents/samples`), and the built UI served by the backend on :8000 (not `npm run dev`: `/collections` is missing from the dev proxy, #163, so the scope menu would have been empty). Headless Chrome driven over CDP with the colour scheme emulated (`prefers-color-scheme` light and dark; dark confirmed with `matchMedia`). Screenshots are in the scratchpad, not committed: `shots/{light,dark}-{1-all-documents,2-scope-manuals,3-empty-scope}.png`.

| State | Light | Dark |
| --- | --- | --- |
| All documents, questions shown | two questions, each with its document title as the muted caption | same |
| After switching to the "Manuals" collection | only the e-bike manual's question; "Searching: Manuals" chip | same (viewed) |
| "Empty shelf" collection (no documents) | no suggestions, nothing in their place, no error (viewed) | none |

Model facts from the same run: the starter-questions job succeeded, and with `qwen2.5:1.5b` it kept questions for 2 of the 4 documents (the e-bike manual and the meeting notes; none for the handbook and the returns policy). That is the small development model, not the reference one; task 1.5 on the M1 with `llama3.1:8b` still decides whether every document keeps questions. The set shown also changed between page loads (different questions from the stored set), which this change does not control. Caption text is truncated with an ellipsis on a long document title. Seen in the screenshots; no fix made.

I viewed light-3 and dark-2 directly; the other four were checked by their extracted suggestion text only.

Follow-up, same day: the starter rows were restyled to the design canvas boards "Chat · starter questions" (a labelled group, the question on its own line clamped to two, the document on a muted second line with an icon, a send arrow, rows 56 px or taller, name "Ask: <question> (from <document>)", full title as tooltip). Seen again in light and dark with the same data: all documents (two questions), "Manuals" (one question, heading "Questions from Manuals"), empty collection (no group, no heading). `npm test` 488/488, lint and `tsc -b` clean. Not built from the board: its "newest documents first" and "a fresh set per new chat" rules are server behaviour (#144), unchanged here.

## Verdict

PASS for #147's change, with one failing check recorded above: the full `npm test` run
failed 1 of 485 in both runs I did, on the #151 flake, not on a #147 test. Strictly by the
FAIL-on-any-failed-check rule this is a FAIL; it is passed here on the owner's decision to
attribute it to #151. Task 1.5 pending.
