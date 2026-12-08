## Checks Run

Run on `feat/154-user-docs-pages` at the final fix commit `72813d9` (contrast and links re-run on it after archiving), rebased on `origin/main` (includes #147 and #156).

- `mkdocs build --strict` -> built, no warnings or errors.
- `python scripts/check_links.py` -> `links ok (421 files)`.
- `python scripts/check_contrast.py site` (new all-pages mode) -> `contrast ok`; every page of the built site, in both schemes, including the six `use/*` pages, `get-started/first-answer` and `get-started/choosing-a-model`.
- `uvx pre-commit run --all-files` -> every hook passes (typos, gitleaks, ruff check, ruff format, whitespace, line endings, large files) except `oxlint`, which cannot start: `frontend/node_modules` is not installed in this worktree. No frontend file changed, so oxlint has nothing to check here; treat it as **pending CI**, not passed.
- `ruff check scripts/capture_screenshots.py scripts/check_contrast.py` -> all checks passed.
- `openspec validate user-docs-pages` -> valid. `openspec validate --all` -> 25 passed, 0 failed.
- `grep -rnE "#[0-9]{2,}|openspec|task 2|\.py\b|\.tsx\b|Screenshot slot"` over `docs/use`, `docs/get-started/{first-answer,choosing-a-model}.md`, `docs/index.md` -> no matches. No new page contains internal module names, issue numbers or contributor jargon.
- Image review: all 10 PNGs in `docs/assets/screens/` (684 KB total) were viewed; they show only the four synthetic sample documents, the "Policies" collection and sample questions. The two Connectors images were retaken by hand (1920x1080) with `llama3.1:8b` and a committed baseline summary; they show a measured, current result.
- `scripts/capture_screenshots.py` -> run for real against the app with `qwen2.5:1.5b` (own compose project): safety gate passed, every chat got a cited answer, the refusal question was refused. Not run against `llama3.1:8b`; the `chat`, `answer`, `documents` and `unanswered` images still show `qwen2.5:1.5b`.

## Confirms

- Use Plumbline tab, seven pages, Home card, two Get started pages: present, linked, and build-clean.
- Claims on the new pages were checked against `frontend/src` and `backend/src/plumbline/features` while writing; the refusal example ("What is the name of the company's CEO?") is an unanswerable PDF golden question and PDF abstention was 1.0 in both #26 runs.
- Capture script reuses `check_contrast.py`'s `chrome()` lookup, adds no dependency, refuses to write unless the database holds only the samples and its own fixed content.
- Contrast check no longer relies on a fixed page list.

## Deviation

- The page set also changed `docs/guides/docs-site.md` and the Get started nav/index (approved).
- Script captures `/` for the chat, not `/app` (the app serves no `/app`); it waits up to 10 minutes for starter questions (approved).
- Three planned slots have no image (first-run welcome, scope menu open, feedback form open); follow-up #166.
- The two Connectors images are 1920x1080, not the script's 1280x800; the other eight are `qwen2.5:1.5b` captures (approved).
- Dark-colour-scheme Chrome flag (`--blink-settings=preferredColorScheme`) is **unverified with the OS in light mode**; the caveat stays in the script's docstring.
- Regenerate is not documented (open question in `proposal.md`).
- `oxlint` pending CI (see above).

## Verdict

PASS (docs-only change; oxlint pending CI, not applicable to the files touched).

## Claims checked against the code

Each line below was looked up in this session (`grep -n`) at the quoted `file:line`. Paths are under `frontend/src` (FE) or `backend/src/plumbline` (BE).

### Unanswered, quality and chat details

| Page claim | Source and quote |
| --- | --- |
| The list shows the most recent 100 | BE `features/unanswered/service.py:16` `LIMIT = 100`; `:65` `"items": [_item(g) for g in shown[:LIMIT]]`; FE `unanswered/UnansweredPage.tsx:281` `Showing the ${items.length} most recent of ${total}` |
| "Re-checking 2 of 5" | FE `unanswered/UnansweredPage.tsx:312` `` `Re-checking ${job.done} of ${job.total}` `` |
| Summary after Re-check all | FE `unanswered/UnansweredPage.tsx:311` `` `Re-checked ${job.total} ... ${job.result.resolved} now answered, ${job.result.failed.length} failed` `` |
| The check keeps going and its progress returns in the same browser tab | FE `unanswered/useRecheckAllJob.ts:14` `Leaving the page stops polling, not the job; a stored id is resumed on mount`; `:18` `sessionStorage.getItem(JOB_KEY)`; `:73` `sessionStorage.setItem(JOB_KEY, id)` |
| Date menu: 7, 30, 90 days, all time; starts at 30 | FE `unanswered/UnansweredPage.tsx:24-27` `Last 7 days`, `Last 30 days`, `Last 90 days`, `All time`; `:318` `useState<Range>(30)`; BE `features/unanswered/service.py:57` `if days not in (None, 7, 30, 90)` |
| The sidebar number counts open questions from the last 30 days | FE `App.tsx:22` `useUnanswered(30)`; `shell/Sidebar.tsx:126` `` `Unanswered (${unansweredCount})` `` |
| "Passes" / "Below bar" pill, red when below | FE `connectors/ConnectorCard.tsx:61` `const pass = result === 'PASS'`; `:64` `'border-destructive text-destructive'`; `:66` `{pass ? 'Passes' : 'Below bar'}` |
| A failed score is red with "(below 0.80)"; 0.80 is marked on each bar | FE `connectors/ConnectorCard.tsx:94` `failed ? 'text-destructive' : ''`; `:96` `` ` (below ${GATE.toFixed(2)})` ``; `:5` `const GATE = 0.8`; `:104` marker at `left: ${GATE * 100}%` |
| Copy shows a tick after copying | FE `components/assistant-ui/elements/thread.aui.tsx:312` `tooltip="Copy"`; `:313-314` `s.message.isCopied` shows `CheckIcon`; `:317` otherwise `CopyIcon` |
| The answer is built whole before anything shows | BE `features/chat/service.py:29` `run to completion first, so only verified answers stream` |
| Refusal text | BE `graph.py:11` `ABSTAIN_MESSAGE = "I can't answer that from the indexed documents."` |
| "Added to Unanswered" only for a refusal across all documents | FE `components/assistant-ui/elements/thread.aui.tsx:286` `abstained={abstained && !scoped}`; `chat/AddedToUnanswered.tsx:17` `Added to Unanswered` |
| A refusal inside a collection is not listed | BE `features/unanswered/repo.py:26-27` `A refusal inside a scope says nothing about missing documents`, `_REFUSED = "(a.abstained AND a.scope IS NULL)"` |
| "Source no longer indexed" | FE `chat/Citations.tsx:24` `Source no longer indexed` (shown when `c.indexed === false`, which only a reopened chat sets) |

### Scope menu, "Searching" and "Searched"

| Page claim | Source and quote |
| --- | --- |
| Header: "Searching all 4 documents" or the collection names | FE `chat/ChatHeader.tsx:14-15` `` `Searching ${scope.map(...)}` ``, `` `Searching all ${documentCount} ...` `` |
| The menu shows "All documents" at first; options All documents and Selected collections | FE `chat/ScopeMenu.tsx:19` `'All documents'`; `:41` `All documents`; `:46` `Selected collections` |
| Unsorted documents are searched only with All documents; the choice applies to this chat | FE `chat/ScopeMenu.tsx:66` `Applies to this chat. Unsorted documents are only searched with All documents.` |
| The box shows "Searching:" and the names | FE `chat/ScopeChip.tsx:12` `Searching: {scope.map((c) => c.name).join(', ')}`; used at `components/assistant-ui/elements/thread.aui.tsx:198` |
| Each answer says "Searched:" | FE `chat/ScopeNote.tsx:20` `Searched: {scope.map(...)}` |
| "Search all documents instead" appears after a refusal or an empty scope | FE `chat/ScopeNote.tsx:21` `(refused \|\| scopeEmpty)`; `:31` `Search all documents instead` |
| It asks once and the chat's choice stays | FE `chat/adapter.ts:23` `asks once with All documents; the chat's scope stays as it is` |
| A refused scoped question says "I can't answer that from <names>" | BE `features/chat/service.py:36` `f"I can't answer that from {names}."` |
| Empty collections: "The selected collections have no documents." | BE `features/chat/service.py:20-22` `not scope["has_documents"]` ... `"The selected collections have no documents."` |

### Starter questions

| Page claim | Source and quote |
| --- | --- |
| Up to three, from different documents | BE `features/starter_questions/service.py:15` `SERVED = 3  # returned per request, from different documents` |
| Written by the chat model from the document's passages | BE `features/starter_questions/service.py:30` `You write starter questions for a document search tool ... Write up to 3 questions` |
| Heading "Questions from your documents", or "Questions from" and the collection names | FE `components/assistant-ui/elements/thread.aui.tsx:137-139` `` `Questions from ${scope.map(...)}` ``, `"Questions from your documents"` |
| Each names its document | FE `chat/ChatPane.tsx:13` `label: q.document_title` |
| Choosing one asks it | FE `components/assistant-ui/elements/thread.aui.tsx:163` `<SuggestionPrimitive.Trigger send asChild>` |
| Narrowed chat: questions only from those collections | FE `chat/starterQuestions.ts:8` `scope?.forEach((c) => params.append('scope', c.id))`; `chat/ChatPane.tsx:42` `useStarterQuestions(scope, ...)` |
| Only the question box when none are ready | FE `components/assistant-ui/elements/thread.aui.tsx:136` `if (!count) return null` |
| They go away when you type or the chat has a message | FE `components/assistant-ui/elements/thread.aui.tsx:91` shown inside `isNewChatView(s) && s.composer.isEmpty`; `:41` `s.thread.messages.length === 0` |
| Written a while after documents are added | BE `features/documents/service.py:49` and `:79` `_queue_starter_questions(runner)` (a background job) |
| Missing ones are written the next time Plumbline starts | BE `api/app.py:85-91` `Documents the sweep missed ... wait for no upload`, `has_unprocessed(conn)`, `runner.submit("starter_questions", {})` |
| Different starter questions on each visit (seen in the images) | BE `features/starter_questions/service.py:232-233` `one random question each` |

### Sample documents

| Page claim | Source and quote |
| --- | --- |
| Four short PDFs from a fictional outdoor-gear shop | `Dockerfile:21` `COPY evals/connectors/pdf/corpus/*.pdf /app/samples/`; `evals/connectors/pdf/corpus/` holds `employee-handbook.pdf`, `meeting-notes-2026-q3.pdf`, `returns-policy.pdf`, `trail-ebike-manual.pdf`; FE `chat/FirstRun.tsx:43` `The samples are four short documents from a fictional outdoor-gear shop.` |
| A returns policy | `evals/corpus-src/returns-policy.md:1` `# Lumen Ridge Outfitters Returns Policy` |
| An e-bike owner manual | `evals/corpus-src/trail-ebike-manual.md:1` `# Lumen Ridge Trail E-Bike Owner Manual` |
| An employee handbook | `evals/corpus-src/employee-handbook.md:1` `# Lumen Ridge Outfitters Employee Handbook` |
| Meeting notes | `evals/corpus-src/meeting-notes-2026-q3.md:1` `# Leadership Meeting Notes, Q3 2026` |
| Most items can be returned within 14 days of delivery | `evals/corpus-src/returns-policy.md:7` `Most items can be returned within 14 days of the delivery date for a full refund.` |
| The footwear return window question has an answer in the samples (boots and trail shoes: 30 days) | `evals/corpus-src/returns-policy.md:13` `boots and trail shoes can be returned within 30 days of delivery` |
| The samples do not name a company CEO | `grep -in "ceo\|chief executive" evals/corpus-src/*.md` -> no matches; the question is `q32` in `evals/connectors/pdf/golden.yaml:255-257`, `answerable: false` |

The corpus files in `evals/corpus-src/` are the source the sample PDFs are generated from (`evals/generate_corpus.py`); the PDFs themselves were not opened in this session.

### Corrected

- `docs/use/asking-questions.md`: "The icon shows a tick for a moment" became "The icon changes to a tick once it has copied". The code shows the tick (`thread.aui.tsx:313-314`) but not how long it stays.
- `docs/use/asking-questions.md`: "because the answer may be in a document outside it" became "because it says nothing about which documents are missing", the wording the code comment supports (`repo.py:26`).
- Nothing else was unsupported.
