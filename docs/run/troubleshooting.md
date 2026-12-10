# Troubleshooting

## "Model server not reachable"

Plumbline can't reach Ollama.

1. Check that Ollama is running on your machine. This command should
   print a list of your models:

   ```bash
   curl http://localhost:11434/api/tags
   ```

2. If Plumbline runs in Docker, check `PLUMBLINE_MODEL_BASE_URL` in your
   `.env` file. It should be `http://host.docker.internal:11434`: inside
   the container, `localhost` is the container itself, not your machine.
3. Restart Plumbline after changing `.env`.

## "Model not installed"

Ollama is running but doesn't have the chat model named in
`PLUMBLINE_LLM`. Download it with the name that setting uses:

```bash
ollama pull llama3.1:8b
```

Do the same for the model in `PLUMBLINE_EMBEDDINGS`, for example
`ollama pull nomic-embed-text`.

## Port 8000 or 5432 is already in use

Plumbline's web page uses port 8000 and its database uses port 5432. If
another program already uses one, `docker compose up` stops with an error
about the port.

- Stop the other program, or
- change the left-hand number of the web port in `docker-compose.yml`. For
  example, `"8001:8000"` serves Plumbline at <http://localhost:8001>.
- move the database by setting `POSTGRES_PORT=5434` in `.env`. Plumbline
  itself reaches its database inside Docker, so it is unaffected. If you
  run the tests, Alembic or the evaluation command from your own shell,
  also set `DATABASE_URL=postgresql://plumbline:plumbline@127.0.0.1:5434/plumbline`
  there; `.env` alone does not move them.

The database is published on `127.0.0.1` only, so other machines on your
network cannot reach it.

Use `127.0.0.1`, not `localhost`, in `DATABASE_URL`. On some Windows setups
`localhost` tries IPv6 first and each connection stalls for several seconds.

## Changing the embedding model

Each embedding model produces vectors of one size, and the database is
built for that size when it is first created. If you switch to a model with
a different size, Plumbline can't use the existing database.

Even a new model with the same vector size needs your documents added
again. Vectors from two different models can't be compared, so answers
draw on poor matches. Plumbline now notices this and warns you; see
[Embedding model mismatch](#embedding-model-mismatch).

!!! warning "Data loss"

    Step 2 deletes everything in the database: your indexed documents, and
    also your questions, answers and ratings.

1. Back up first if you need anything in it ([Your data](your-data.md)).
2. Run `docker compose down -v`.
3. Set `PLUMBLINE_EMBEDDINGS` and `PLUMBLINE_EMBEDDING_DIM` to the new
   model and its vector size (see [Configuration](configuration.md)).
4. Start Plumbline again with `docker compose up` and add your documents
   again.

## Embedding model mismatch

**What you see:** a toast on the chat page. It says your documents were
indexed with one embedding model but another is configured. It stays until
you dismiss it with ×, and comes back on the next page load. The sidebar's
model card also shows an "Embeddings don't match" button that stays until the
problem is fixed; click it to bring the toast back. When you upload, a message
names both models and says the documents were indexed with a different one.
Chat still works, but answers may be poor, and uploads and the sample
documents are refused until this is fixed.
Re-uploading a file that is already indexed still succeeds: nothing
new is stored, so there is nothing to mismatch.

**Why:** `PLUMBLINE_EMBEDDINGS` no longer matches the model that indexed
your documents. Vectors from different models can't be compared, even when
they have the same size.

**Two ways to fix it:**

1. Set `PLUMBLINE_EMBEDDINGS` back to the model named as indexed, and
   restart Plumbline. Nothing is lost.
2. Keep the new model and re-embed your documents in place. Send
   `POST /documents/re-embed` (for example `curl -X POST
   http://localhost:8000/documents/re-embed`); a button in the app follows
   later ([#200](https://github.com/AaronProbha18/Plumbline/issues/200)). It
   re-embeds each document from the text Plumbline already stores, so you
   keep your documents, answers and starter questions, and need no
   re-upload. Follow it with `GET /jobs/{job_id}`. If the job reports
   documents under `failed`, send the request again: it takes only the
   documents still on the old model.
   If the new model has a different vector size, Plumbline refuses with a
   409 and changes nothing; follow
   [Changing the embedding model](#changing-the-embedding-model) instead.

While a re-embed runs, chat searches only documents already on the new
model, so answers can miss sources until it finishes. A question that gets
no answer because documents were left out says how many ("2 documents use
another embedding model and weren't searched") and is not added to
Unanswered. Uploads stay refused until the run ends; the message says
"Re-embedding is in progress (3 of 12). Upload again when it finishes."

If Plumbline can't reach the embedding model when you start the run, it
answers 503 and starts nothing. If the model becomes unreachable during the
run (three documents in a row fail), the job ends as failed with "embedding
model unreachable"; start the model service and send the request again.

The model ids are compared as exact text. If the toast names
`ollama:nomic-embed-text` and `ollama:nomic-embed-text:latest`, they are
different to Plumbline even if Ollama treats them as one model: write the id
the way it was written when the documents were added.

## Answers are slow on a Mac

On a Mac, Ollama inside Docker doesn't use the GPU. Run Ollama as the
normal Mac app instead, and set `PLUMBLINE_MODEL_BASE_URL` to
`http://host.docker.internal:11434` so Plumbline reaches it
([Model providers](model-providers.md)).
