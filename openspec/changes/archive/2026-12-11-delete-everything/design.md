## Context

History lives in `conversations`, `answers` (with stored passages since #218), `feedback` and `unanswered_questions`. Documents cascade to `chunks`, `document_collections`, `starter_questions` and `starter_question_runs`. `answers.conversation_id` is `ON DELETE SET NULL`, `feedback.answer_id` is `ON DELETE CASCADE`, and `unanswered_questions.resolved_document_id` is `ON DELETE SET NULL`. `jobs` has two kinds, `recheck_all` and `starter_questions` (migration 0009), whose `payload` and `result` hold only public ids, and a unique partial index allowing one queued or running row per kind. Jobs end in `JobRunner._finish` (`infra/jobs.py:134`), on a stale runner at submit (`:72`), and in `recover_interrupted` at startup (`:94`). The candidates file comes from the developer CLI `plumbline-feedback-export` and is never written by the app. The app has no CORS middleware.

## Decisions

### One transaction, not a job

- **Choice**: the action runs its deletes in one transaction inside the request.
- **Alternatives**: a background job on #101's runner (needs a new job kind, progress UI and the one-active-per-kind rule for no benefit at this size).
- **Why**: measured on 2026-12-10 on a throwaway Postgres 18 (pgvector image in Docker), on a laptop with an Intel Core i5-1335U, 16 GB RAM and an SSD. The synthetic history had 2,000 chats, 10,000 answers with five 600-byte passages each, 2,000 ratings, 1,000 unanswered questions, 100 finished jobs, and 1,000 documents with 30,000 chunks of 768 dimensions, about 158 MB in all. Three runs, each rolled back:
  - history only: 95–135 ms (`answers` 59–87 ms, `conversations` 22–28 ms, the rest under 13 ms);
  - with documents: 0.6–0.8 s (the `documents` cascade 530–690 ms).
- **ADR**: none (local to this change).

### Order and scope of the deletes

- **Choice**: `feedback`, `answers`, `conversations`, `unanswered_questions`, then `jobs WHERE state IN ('succeeded','failed')`. With `include_documents`, also `documents`, which cascades to chunks, membership and starter questions. `collections` are kept (empty after a documents delete), matching #191's criterion "collection membership". Queued and running jobs are never touched.
- **Why**: delete-everything leaves both kinds running. A running `recheck_all` counts each id it can no longer find as `failed` and goes on (`unanswered/service.py:153`). It records nothing new, so it can't recreate deleted rows. Its own row stays, and the one-active-per-kind index is untouched. A running `starter_questions` sweep already skips a deleted document: `process_document` stores nothing and returns 0 kept when `lock_document` finds it gone (`starter_questions/service.py`), and `_record_failure` does nothing for it. Task 1.4 pins that with a test rather than changing code, unless the test shows a gap.
- **ADR**: none.

### How the API action is protected

- **Choice**: `POST /data/delete-everything` with the JSON body `{"confirm": "delete everything", "include_documents": bool}`.
  - The body is required, and `confirm` must equal `delete everything` exactly. Anything else returns 422 with the safe message and deletes nothing.
  - The request must be `Content-Type: application/json`. A `text/plain` request whose body is valid JSON gets 422 and deletes nothing. A plain HTML form or a "simple" cross-site `fetch` can send `text/plain` with no preflight, so this check is what actually protects the action. Whether FastAPI rejects a `text/plain` JSON body by default is UNVERIFIED for the installed version; if the test shows it accepts one, the route checks the header itself.
  - It's a `POST` with a JSON body, so a link, a prefetch or a plain HTML form can't trigger it. A cross-site page would need a CORS preflight, and the app sends no CORS headers, so the browser blocks it (UNVERIFIED in a browser; confirm with a test that an `OPTIONS` preflight gets no `Access-Control-Allow-Origin`).
  - The UI sends the request only after the person has typed the same phrase.
- **Alternatives**: `DELETE /data` (no body by convention, so it's too easy to call by accident); a token issued by a first call (a two-step flow, more than a single-user install needs).
- **Why**: a stray call, a script typo or a crawler can't wipe the data, and the phrase is the same in the UI and the API.
- **ADR**: none.

### Prune jobs on finish

- **Choice**: one helper, `prune_finished(conn, kind)`, runs in the same transaction wherever a job becomes `succeeded` or `failed`: `_finish`, the stale-runner path and `recover_interrupted`. It deletes finished rows of that kind except the 20 with the latest `finished_at`. Queued and running rows are never in its `WHERE`.
- **Alternatives**: prune at startup (the table grows between restarts); a scheduled sweep (more machinery).
- **Why**: the table never holds more than 20 finished rows per kind plus the active one.
- **Index**: none needed. The prune reads at most about 21 rows per kind, so `db-change` stays "no".
- **ADR**: none.

### Settings page

- **Choice**: a new `/app/settings` page, from the sidebar item "Settings" at the bottom above the model card (boards "Settings", "Settings-Confirm", "Settings-Dark"). It has one section, "Your data", with a danger card whose deleted and kept lists match the proposal's table. The confirm is an alertdialog: focus starts in the text field, the delete button stays disabled until the field equals `delete everything`, and Escape or Cancel closes with nothing sent. After success, a success toast (#212's `useToast` if merged, otherwise a `role="status"` line that #212's migration picks up) and an empty new chat. The theme switch stays in the header only.
- **ADR**: none.

## Interfaces

```python
class DeleteEverythingRequest(BaseModel):
    confirm: str                 # must equal "delete everything"
    include_documents: bool = False

class DeleteEverythingResponse(BaseModel):
    conversations: int
    answers: int
    feedback: int
    unanswered_questions: int
    jobs: int                    # finished rows only
    documents: int               # 0 unless include_documents
```

## Data

No migration and no new index. Deletes use existing cascades.

No files on disk are deleted. Plumbline never stores uploaded files (`docs/run/your-data.md`: "The original file isn't" kept); only the parsed title, file name and passages go into Postgres. The bundled samples in `/app/samples` ship read-only with the image and are not touched.

## Risks / Open Questions

- The CORS claim is UNVERIFIED in a browser; the preflight test settles it.
- A chat open in another tab keeps showing its messages until reloaded. That's acceptable on a single-user install, and the next request for it returns "Conversation not found".
