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

https://github.com/user-attachments/assets/dff6077b-1fc1-48f3-bed0-e9558695d972

**Status:** pre-alpha. PDF and Word (DOCX) documents, local models via
Ollama; other providers need an extra package (see
[Run it > Model providers](docs/run/model-providers.md)).

## How trust works

Every answer cites the passages it relies on, with the document title and a
page number or heading path, and you can open each one. When the retrieved
passages don't support an answer, Plumbline says so rather than guess.
Each connector is gated by an evaluation run: correctness, faithfulness and
abstention on unanswerable questions must each reach 0.80, scored by an LLM
judge that is itself checked against human labels first.

## Quickstart

With [Docker](https://docs.docker.com/get-docker/) running (on a Mac,
[Ollama](https://ollama.com/download) too):

```bash
# macOS and Linux
curl -fsSL https://github.com/AaronProbha18/Plumbline/releases/latest/download/install.sh | sh
```

```powershell
# Windows (PowerShell)
irm https://github.com/AaronProbha18/Plumbline/releases/latest/download/install.ps1 | iex
```

It picks models that fit your machine, starts Plumbline and opens
<http://localhost:8000>. What it does, how to check the script before
running it, and the options:
[Get started > Install](docs/get-started/install.md). The rest of the user
documentation starts at the [docs home](docs/index.md). To use a provider
other than Ollama, see
[Run it > Model providers](docs/run/model-providers.md).

> The links work once the first GitHub Release with the install files is
> published. Until then, clone the repository and run `sh install.sh`
> (`.\install.ps1` on Windows).

## Development

To build and run the whole app from source: `docker compose up --build`
(app on :8000; `docker compose up` alone pulls the published image).
To work on the code:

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

The settings the backend reads are in
[Run it > Configuration](docs/run/configuration.md). The guides for
contributors are under *Develop* on the docs site, and listed in
[Learn more](#learn-more).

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
sh scripts/smoke.sh                                  # whole stack: health, one upload, one chat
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
