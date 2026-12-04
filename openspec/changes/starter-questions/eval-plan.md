## Applicability

Not an answer-quality change (triage decision): retrieval, the answer prompt, the model and the judge are unchanged, so `plumbline-eval` is not run. The new question-writing prompt is measured instead by the job's own `kept / generated` share.

## Measure

- **Samples, faked model** (in the test suite): every stored question for the sample documents is answered with citations, not refused.
- **One real run** on the reference M1 with the baseline chat and embedding models: index the samples, let the job finish, and record `{documents, generated, kept}` and the kept share per document in `verification.md`.

## Pass rule

No gate on the share. The run must finish `succeeded`, store at most 3 questions per document, and every stored question must pass the retrieval check by construction. A share below one in three is reported as a finding for a prompt follow-up, not a failure.

## How to Run (M1 checklist)

One real run on the reference M1, with the baseline models. Task 4.2 stays open until its numbers are in `verification.md`.

**Before you start**
1. **Branch and dependencies:** check out `feat/144-starter-questions`, then `uv sync --locked --extra ollama` in `backend/`.
2. **Baseline models:** `ollama list` shows `llama3.1:8b` and `nomic-embed-text`. Do not pull newer versions of those tags first: a re-pulled tag can be a different model.
3. **Settings** (`.env`): `PLUMBLINE_LLM=ollama:llama3.1:8b`, `PLUMBLINE_EMBEDDINGS=ollama:nomic-embed-text`, `PLUMBLINE_ABSTAIN_THRESHOLD=0.3`, `PLUMBLINE_EMBEDDING_DIM=768`, `PLUMBLINE_MODEL_BASE_URL=http://localhost:11434` (Ollama runs natively on the Mac for the GPU).
4. **A database with only the four samples.** The job processes every document that has no row in `starter_question_runs`, so documents already indexed would be processed too and change the numbers. Use a fresh database (`docker compose down -v`, then `docker compose up -d db`; this deletes indexed documents) and `uv run alembic upgrade head` (head must be `0009`).
5. **The machine:** plugged in, Low Power Mode off, nothing else using Ollama.

**Running**
6. From `backend/`, start the API: `uv run fastapi dev src/plumbline/api/app.py`.
7. Index the samples: `curl -X POST http://localhost:8000/documents/samples`. The response lists four `indexed` files and no `failed`; it returns before the job finishes.
8. Find the job (no endpoint lists jobs, so read the table; `psql` below uses the compose defaults, change `-U` and `-d` if you set your own): `docker compose exec db psql -U plumbline -d plumbline -c "SELECT public_id, state FROM jobs WHERE kind = 'starter_questions' ORDER BY created_at DESC"`. Poll `GET /jobs/<public_id>` until `state` is `succeeded`. Keep the Mac awake with `caffeinate -i` meanwhile.
9. A `failed` job (`job failed`) means the model was unreachable or unusable: read the API log and fix it. The unfinished document stays unprocessed, but a new job starts only when an upload creates a document (running the samples again creates nothing), so for a clean run start again from step 4.

**After the run**
10. Record the job's `result` (`{documents, generated, kept}`) from `GET /jobs/<public_id>`.
11. Record the share per sample document: `docker compose exec db psql -U plumbline -d plumbline -c "SELECT d.title, r.generated, r.kept FROM starter_question_runs r JOIN documents d ON d.id = r.document_id ORDER BY d.title"`.
12. Check against the pass rule: `succeeded`, at most 3 kept per document, `documents` is 4. Report `kept / generated` below one in three as a finding for a prompt follow-up.
13. Put both in `verification.md`, then tick 4.2 in `tasks.md`. Read the stored questions once (`SELECT question FROM starter_questions`) for anything odd; this is a check by eye, not a gate.
