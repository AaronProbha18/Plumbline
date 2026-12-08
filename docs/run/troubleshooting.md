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
again. Vectors from two different models can't be compared, and without
re-adding, answers would quietly draw on poor matches with no error.

!!! warning "Data loss"

    Step 2 deletes everything in the database: your indexed documents, and
    also your questions, answers and ratings.

1. Back up first if you need anything in it ([Your data](your-data.md)).
2. Run `docker compose down -v`.
3. Set `PLUMBLINE_EMBEDDINGS` and `PLUMBLINE_EMBEDDING_DIM` to the new
   model and its vector size (see [Configuration](configuration.md)).
4. Start Plumbline again with `docker compose up` and add your documents
   again.

## Answers are slow on a Mac

On a Mac, Ollama inside Docker doesn't use the GPU. Run Ollama as the
normal Mac app instead, and set `PLUMBLINE_MODEL_BASE_URL` to
`http://host.docker.internal:11434` so Plumbline reaches it
([Model providers](model-providers.md)).
