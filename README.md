<h1>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/brand/plumbline-logo-dark.svg">
    <img alt="Plumbline" src="docs/brand/plumbline-logo.svg" height="64">
  </picture>
</h1>

[![CI](https://github.com/AaronProbha18/Plumbline/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/AaronProbha18/Plumbline/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue.svg)](backend/pyproject.toml)
![Status: pre-alpha](https://img.shields.io/badge/status-pre--alpha-orange.svg)
![FastAPI](https://img.shields.io/badge/backend-FastAPI-009688.svg)
![React 19](https://img.shields.io/badge/frontend-React%2019-61dafb.svg)
![PostgreSQL + pgvector](https://img.shields.io/badge/database-PostgreSQL%20%2B%20pgvector-336791.svg)

Open-source retrieval-augmented generation: plug in a source through a
connector, ask questions, and get answers that cite where they came from -
or say the answer is not in your sources. Answer quality is measured, not
assumed: every supported connector must clear an 80% accuracy bar on its
evaluation set.

[![Plumbline launch video: cited answers, honest abstention, a 0.80 quality gate](docs/assets/launch/brag.jpg)](docs/assets/launch/brag.mp4)

*20-second launch video (click to play). Made with [/brag-slim](https://github.com/latent-spaces/brag); the question, answer and document name in it are fictional.*

**Status:** pre-alpha. PDF and Word (DOCX) documents, local models via
Ollama or any provider LangChain supports.

## How trust works

Every answer cites the passages it relies on, with the document title and a
page number or heading path, and you can open each one. When the retrieved
passages don't support an answer, Plumbline says so rather than guess.
Each connector is gated by an evaluation run: correctness, faithfulness and
abstention on unanswerable questions must each reach 0.80, scored by an LLM
judge that is itself checked against human labels first.

## Quickstart (Docker)

You need Docker and a model provider. The reference setup is a 16 GB Apple
M1 running [Ollama](https://ollama.com) natively, so it uses the GPU.

1. **Models** (check the Ollama library for current tags):

   ```bash
   ollama pull llama3.1:8b
   ollama pull nomic-embed-text
   ```

2. **Configure:**

   ```bash
   cp .env.example .env
   ```

   | Variable | Required | Example | Purpose |
   | --- | --- | --- | --- |
   | `PLUMBLINE_LLM` | yes | `ollama:llama3.1:8b` | chat model, as `provider:model` |
   | `PLUMBLINE_EMBEDDINGS` | yes | `ollama:nomic-embed-text` | embedding model |
   | `PLUMBLINE_EMBEDDING_DIM` | yes | `768` | vector size of that embedding model; fixed at first start |
   | `PLUMBLINE_MODEL_BASE_URL` | in Docker | `http://host.docker.internal:11434` | where the container reaches Ollama on your machine |
   | `PLUMBLINE_JUDGE_LLM` | for evals | `ollama:llama3.1:8b` | eval judge; deliberately separate from the chat model |
   | `PLUMBLINE_ABSTAIN_THRESHOLD` | no | `0.3` | minimum retrieval similarity before answering |
   | `DATABASE_URL` | no | `postgresql://plumbline:plumbline@localhost:5432/plumbline` | defaults to the compose `db` service on localhost; compose sets its own for the app |
   | `POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_DB` | no | `plumbline` | database credentials; the defaults are for local use only |

   (`PLUMBLINE_UI_DIR` is set by the Docker image to serve the built UI;
   you don't set it.)

   Have a database from before the rename? Set `POSTGRES_USER`,
   `POSTGRES_PASSWORD` and `POSTGRES_DB` (or `DATABASE_URL`) to the values it was
   created with; the new defaults only apply to a fresh database.

3. **Run:**

   ```bash
   docker compose up --build
   ```

   Open <http://localhost:8000>, upload a PDF or DOCX, and ask a question.
   To check the whole stack from a terminal, run `sh scripts/smoke.sh`.

> **Changing the embedding model** changes the vector size, and the
> database column is fixed at first start. Run `docker compose down -v`
> (this deletes indexed documents), update `PLUMBLINE_EMBEDDING_DIM`, and
> start again.

Other providers: install their LangChain package by building with
`--build-arg PROVIDER=<extra>`. Only `ollama` is wired up today; add an extra in
`backend/pyproject.toml` for others.

## Development

```bash
docker compose up -d db                     # Postgres + pgvector only

cd backend
uv sync --extra ollama
uv run alembic upgrade head                 # needs PLUMBLINE_EMBEDDING_DIM
uv run fastapi dev src/plumbline/api/app.py   # API on :8000

cd frontend
npm install
npm run dev                                 # UI on :5173, proxies the API
```

### Hooks

```bash
uvx pre-commit install    # once per clone; Ruff, oxlint, typos, gitleaks, whitespace
```

They run only the fast checks on staged files. What each one does, and what
to do when one changes a file:
[docs/guides/pre-commit.md](docs/guides/pre-commit.md).

### Tests

```bash
cd backend && uv run ruff check . && uv run pytest   # DB tests skip if Postgres is down
cd frontend && npm run lint && npm test
```

On Windows, run the frontend tests from a path with an **upper-case drive
letter** (`D:\...`). From `d:\...`, Vitest loads itself twice and every
suite fails with "failed to find the current suite".

### Evaluations

`uv run plumbline-eval` scores every connector against its golden set and
exits 0 (pass), 1 (a connector is below 0.80) or 2 (judge not validated, so
no result). See [evals/README.md](evals/README.md).

## Contributing

Work starts as a GitHub issue: pick the **Feature or change** or **Bug**
form. A maintainer triages it into a planned change (`/rag-triage`), then
it's built task by task into a draft PR (`/rag-quick`). The issue is the
source of truth throughout. The loops, labels and rules are in
[AGENTS.md](AGENTS.md#workflow); review uses [REVIEW.md](REVIEW.md).
Use synthetic data only, never real documents or personal data: the
app stores every question and answer locally, with no retention limit.

## Learn more

- [docs/architecture/overview.md](docs/architecture/overview.md) - how the system fits together: flows, boundary rules, data model
- [datamodel/README.md](datamodel/README.md) - the YAML data model toolkit: validate, DDL, migrations, explorer
- [docs/guides/backend-development-guide.md](docs/guides/backend-development-guide.md) - rules for backend code
- [docs/guides/frontend-development-guide.md](docs/guides/frontend-development-guide.md) - rules for the chat UI
- [docs/guides/connector-development-guide.md](docs/guides/connector-development-guide.md) - write your own connector
- [AGENTS.md](AGENTS.md) - stack, workflow, contribution rules
- [docs/adr/](docs/adr/) - architecture decisions
- [LICENSE](LICENSE) - MIT
