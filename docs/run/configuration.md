# Configuration

Plumbline reads its settings from environment variables. When you run it
with Docker, put them in the `.env` file next to `docker-compose.yml`
(created from `.env.example` in [Install](../get-started/install.md)), then
stop Plumbline with ++ctrl+c++ and run `docker compose up` again. An empty or whitespace-only value counts as unset and uses the default.

| Variable | Default | What it does |
| --- | --- | --- |
| `PLUMBLINE_LLM` | none; required | The chat model that writes answers, as `provider:model`, for example `ollama:llama3.1:8b`. Only `ollama` is supported; any other provider stops Plumbline at startup, naming the supported ones. |
| `PLUMBLINE_EMBEDDINGS` | none; required | The model that turns documents and questions into vectors for searching, for example `ollama:nomic-embed-text`. |
| `PLUMBLINE_EMBEDDING_DIM` | none; required | The vector size of the embedding model, a positive whole number, for example `768` for `nomic-embed-text`. Fixed when the database is first created; to change it, see [Troubleshooting](troubleshooting.md). |
| `PLUMBLINE_MODEL_BASE_URL` | not set | Where Plumbline reaches the model server. Not set means Ollama's own address, `http://localhost:11434`. In Docker with Ollama on your machine, use `http://host.docker.internal:11434`. |
| `PLUMBLINE_JUDGE_LLM` | none; only for evaluations | The model that scores answers when you run the evaluations, for example `ollama:qwen2.5:7b`. Kept separate from the chat model on purpose. |
| `PLUMBLINE_ABSTAIN_THRESHOLD` | `0.3` | The minimum similarity between a question and a passage before Plumbline will answer from it. Must be a number. |
| `DATABASE_URL` | `postgresql://plumbline:plumbline@127.0.0.1:5432/plumbline` | Where the database is. The default points at the Docker database on your own machine; Docker Compose sets its own value for the app. |
| `POSTGRES_PORT` | `5432` | The port the Docker database is published on, on your own machine only. If you change it, set `DATABASE_URL` to the same port in your shell; `.env` does not move the tests, Alembic or the evaluation command. |
| `POSTGRES_USER` | `plumbline` | The database user the Docker database is created with. The default is for local use only. |
| `POSTGRES_PASSWORD` | `plumbline` | The password for that user. The default is for local use only. |
| `POSTGRES_DB` | `plumbline` | The name of the database. |
| `PLUMBLINE_DB_POOL_MIN` | `1` | How many database connections Plumbline keeps open. A whole number, at least 1, and not more than `PLUMBLINE_DB_POOL_MAX`. |
| `PLUMBLINE_DB_POOL_MAX` | `5` | The most database connections Plumbline opens at once. A whole number, at least 1. |
| `PLUMBLINE_EVAL_SUMMARY` | `evals/reports/latest.summary.json` | The evaluation results file that the Connectors and quality page reads. In Docker, see [Showing eval results](eval-results.md). |
| `PLUMBLINE_SAMPLES_DIR` | Set by the image; you don't set it | The folder of sample documents behind **Try the sample documents**. |
| `PLUMBLINE_UI_DIR` | Set by the image; you don't set it | The folder the chat interface is served from. |

## If you already have a database

The new `POSTGRES_USER`, `POSTGRES_PASSWORD` and `POSTGRES_DB` defaults
apply only to a fresh database. If your database was created with other
values, for example before Plumbline was renamed, set these three (or
`DATABASE_URL`) to the values it was created with.

## Changing the embedding model

Plumbline records which `PLUMBLINE_EMBEDDINGS` model indexed each document.
If you change the setting while documents indexed with another model are
still stored, Plumbline warns you in the chat and refuses new uploads until
the two agree. Write the id exactly the same way each time:
`ollama:nomic-embed-text` and `ollama:nomic-embed-text:latest` count as
different models. Documents added before Plumbline recorded the model are
taken to be indexed with the model set the first time you start this version.

The two ways out, and the steps, are in
[Troubleshooting](troubleshooting.md#embedding-model-mismatch).
