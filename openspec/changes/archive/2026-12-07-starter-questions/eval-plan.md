## Applicability

Not an answer-quality change (triage decision): retrieval, the answer prompt, the model and the judge are unchanged, so `plumbline-eval` is not run. The new question-writing prompt is measured instead by the job's own `kept / generated` share.

## Measure

- **Samples, faked model** (in the test suite): every stored question for the sample documents is answered with citations, not refused.
- **One real run** on the Windows development laptop with `ollama:qwen2.5:1.5b` as chat model and `ollama:nomic-embed-text` as embeddings: index the samples, let the job finish, and record in `verification.md` the job's `{documents, generated, kept}`, the actual `GET /starter-questions` response for all documents and for one collection, and a few kept questions, quoted.

## Pass rule

No gate on the share. The run must finish `succeeded`, store at most 3 questions per document, and every stored question must pass the retrieval check by construction. A share below one in three is reported as a finding for a prompt follow-up, not a failure.

**How to read the result.** A 1.5B model is a pessimistic test of the prompt: if its questions pass the check, the reference model's will too. If few pass, record it as a lower bound for this model, not as the feature failing. #147's manual check with the reference model shows the real picture.

## How to Run (Windows laptop checklist)

One real run on the Windows development laptop with a small model (a pessimistic test, see above). Task 4.2 stays open until its record is in `verification.md`.

**Before you start**
1. **Branch and dependencies:** check out `feat/144-starter-questions`, then `uv sync --locked --extra ollama` in `backend/`.
2. **Models:** `ollama list` shows `qwen2.5:1.5b` and `nomic-embed-text` (both already pulled on the laptop). Do not pull other versions first.
3. **Settings** (`.env`): `PLUMBLINE_LLM=ollama:qwen2.5:1.5b` **for this run only** (put the previous value back afterwards), `PLUMBLINE_EMBEDDINGS=ollama:nomic-embed-text`, `PLUMBLINE_ABSTAIN_THRESHOLD=0.3`, `PLUMBLINE_EMBEDDING_DIM=768`, and `PLUMBLINE_MODEL_BASE_URL` pointing at the Ollama that holds the models (default `http://localhost:11434`). `PLUMBLINE_JUDGE_LLM` does not matter: nothing is judged.
4. **A database with only the four samples.** The job processes every document that has no row in `starter_question_runs`, so documents already indexed would be processed too and change the numbers. Use a fresh database (`docker compose down -v`, then `docker compose up -d db`; this deletes indexed documents) and `uv run alembic upgrade head` (head must be `0009`).

**Running**
5. From `backend/`, start the API: `uv run fastapi dev src/plumbline/api/app.py`.
6. Index the samples: `curl -X POST http://localhost:8000/documents/samples`. The response lists four `indexed` files and no `failed`; it returns before the job finishes.
7. Find the job (no endpoint lists jobs, so read the table; `psql` below uses the compose defaults, change `-U` and `-d` if you set your own): `docker compose exec db psql -U plumbline -d plumbline -c "SELECT public_id, state FROM jobs WHERE kind = 'starter_questions' ORDER BY created_at DESC"`. Poll `GET /jobs/<public_id>` until `state` is `succeeded`.
8. A `failed` job (`job failed`) means the model was unreachable or unusable: read the API log and fix it. The unfinished document stays unprocessed, but a new job starts only when an upload creates a document (running the samples again creates nothing), so for a clean run start again from step 4.
9. Put one or two of the sample documents in a collection (the UI's Collections page), and note its `col_` id.

**After the run**
10. Record the job's `result` (`{documents, generated, kept}`) from `GET /jobs/<public_id>`.
11. Record the actual responses, as returned: `GET http://localhost:8000/starter-questions` (all documents) and `GET http://localhost:8000/starter-questions?scope=<col_id>` (the collection). Questions are picked at random per call, so one call each is enough.
12. Record the share per sample document: `docker compose exec db psql -U plumbline -d plumbline -c "SELECT d.title, r.generated, r.kept FROM starter_question_runs r JOIN documents d ON d.id = r.document_id ORDER BY d.title"`. Quote a few kept questions: `SELECT question FROM starter_questions LIMIT 5`.
13. Check against the pass rule: `succeeded`, at most 3 kept per document, `documents` is 4. A low `kept / generated` is a lower bound for this model, not a failure.
14. Put all of it in `verification.md`, restore `PLUMBLINE_LLM` in `.env`, then tick 4.2 in `tasks.md`.
