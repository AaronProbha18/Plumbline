Issue: #191

## Why

Plumbline keeps every question, answer, rating and note forever, with no way to remove them, and its `jobs` table grows without bound. The maintainer decided data is kept until the person deletes it (#192), and that needs a delete-everything action and job pruning.

## What Changes

- **A Settings page** (sidebar item "Settings" at the bottom, above the model card; design boards "Settings", "Settings-Confirm" and "Settings-Dark"). It has one section, "Your data", with a danger card that lists exactly what is deleted and kept, an "Also delete documents" choice, and the candidates-file line.
- **Confirmation:** an alertdialog where the person types `delete everything` to enable the delete button. Focus starts in the field, and Escape or Cancel closes with nothing deleted. There is no Undo. Afterwards a success toast (#212's hook, or an inline message if #212 hasn't merged) and an empty new chat.
- **`POST /data/delete-everything`:** JSON body `{"confirm": "delete everything", "include_documents": false}`, where `include_documents: bool = false` is the "Also delete documents" choice. The request must be `Content-Type: application/json`. A missing or different `confirm` returns 422 and deletes nothing. It runs in one transaction and returns per-table counts.
- **Job pruning:** whenever a job ends in `succeeded` or `failed`, in the same transaction, only the 20 most recent finished rows of that kind are kept. Queued and running rows are never pruned.
- **Docs:** `docs/run/privacy.md`, `docs/run/your-data.md`, the README retention sentence and `docs/architecture/overview.md` describe keep-until-deleted, the action, the pruning, and the candidates file.

### What the action deletes and keeps

| Table | Always | With "Also delete documents" |
| --- | --- | --- |
| `conversations` (chats) | deleted | deleted |
| `answers` (questions and answers, with stored passages) | deleted | deleted |
| `feedback` (ratings and notes) | deleted | deleted |
| `unanswered_questions` | deleted | deleted |
| `jobs`, finished rows (re-check results) | deleted | deleted |
| `jobs`, queued or running rows | kept | kept |
| `documents` | kept | deleted |
| `chunks` (indexed passages) | kept | deleted (cascade) |
| `document_collections` (collection membership) | kept | deleted (cascade) |
| `starter_questions`, `starter_question_runs` | kept | deleted (cascade) |
| `collections` (names) | kept | kept, empty |
| `evals/feedback/candidates.yaml` (file from the developer CLI `plumbline-feedback-export`) | not touched; the card says to delete it by hand if the export was run | same |

### The card's wording (plain-words version of the table)

- **Deleted:** Chats and their answers, including quoted passages · Feedback on answers · Unanswered questions, open and dismissed · Re-check history
- **Kept:** Documents, their indexed passages and starter questions, unless "Also delete documents" is ticked · Collections (left empty if documents are deleted) · A re-check that is still running · Model and connector settings · Your theme choice (stored in this browser)
- **Checkbox:** "Also delete documents". When ticked, the dialog's description says documents are deleted too.
- **Footer:** "If you ran `plumbline-feedback-export`, delete `evals/feedback/candidates.yaml` yourself. Plumbline doesn't manage that file."

## Non-Goals

- Time-limited retention.
- Per-item deletion beyond what exists.
- Encryption at rest or data export.
- Deleting the candidates file (the app never writes it).

## Capabilities

### New

- `data-retention`: the Settings page, the delete-everything action and the job pruning.

### Modified

- `app-shell`: the sidebar gains a Settings item.

## Risk

| Area | Yes/No | Note |
| --- | --- | --- |
| Answer quality (retrieval, ranking, chunking, embeddings, prompts, graph) | No | Deletes history; retrieval untouched. |
| Connector / ingestion | No | Documents are deleted only by explicit choice, through the existing cascades. |
| Auth / document ACLs | No | Single-user install. |
| Public API or stream contract | Yes | New `POST /data/delete-everything` and its response model. |
| Persistence / migration | Yes | Bulk deletes and a prune on `jobs`; no migration expected (see design). |
| New external dependency or service | No | |

## Impact

- Backend: new `features/data/` (routes, service, repo, schemas), `infra/jobs.py` (prune on finish), OpenAPI fixture, `test_response_bytes.py`.
- Frontend: `shell/Sidebar.tsx`, `shell/route.ts`, a new `settings/` page and dialog.
- Docs: `docs/run/privacy.md`, `docs/run/your-data.md`, `README.md`, `docs/architecture/overview.md`.
