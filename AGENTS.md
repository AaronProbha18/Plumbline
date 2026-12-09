# AGENTS.md

Tool-neutral source of truth for anyone (human or AI agent) working in this
repo. Tool-specific notes live elsewhere (`CLAUDE.md` for Claude Code).

## Purpose

Plumbline is a retrieval-augmented generation (RAG) application. Content
enters through **connectors**, is indexed, and is answered over by a
LangGraph agent, behind a chat UI.

## Stack

| Layer | Choice | ADR |
| --- | --- | --- |
| Agent / orchestration | Python, LangGraph (embedded in FastAPI) | - |
| API | FastAPI | - |
| Frontend | React + Vite, assistant-ui styled kit (vendored), Tailwind v4 | 0003 (Accepted) |
| Connectors | Pluggable, entry-point discovered | 0001 |
| Store | Postgres + pgvector | 0002 (Accepted) |
| Open source | MIT | - |
| Answer trust bar | >= 80% per connector, cited, abstains | - |

Versions are not pinned here; check the lockfiles.

## Layout

```text
backend/                   Python package `plumbline` (uv project)
  src/plumbline/
    api/app.py             create_app(): includes the routers, serves the built UI in Docker
    api/deps.py            dependency providers, model caches
    features/<name>/routes.py  one APIRouter per feature (ADR 0005)
    connectors/            contract.py (v1), registry.py (entry points),
                           builtin/ (pdf, docx), testing/ (conformance kit)
    ingest/                pipeline.py (hash -> dedupe -> parse -> chunk -> embed -> atomic insert),
                           chunking.py (section-preserving splitter); re-exports ParseError
    answering/             graph.py (LangGraph: retrieve -> generate | abstain), prompts.py,
                           retrieval.py (DEFAULT_TOP_K); the graph takes a `Retriever` (core/protocols.py)
    infra/pgvector.py      PgVectorRetriever: cosine top-k over chunks, scope applied in SQL
    models.py              chat / embedding / judge models from env
    db.py                  DATABASE_URL with the local default
    evals/                 golden + label loaders, judge, scoring, runner (plumbline-eval)
  migrations/              Alembic, hand-written SQL
  tests/                   pytest; `db` marker needs Postgres, `llm` needs Ollama
frontend/                  Vite + React + assistant-ui + Tailwind v4
  src/chat/                SSE parser, assistant-ui adapter, citations
  src/upload/              upload control
  src/components/          vendored assistant-ui kit + shadcn ui (trimmed, ADR 0003)
evals/                     eval DATA only: corpus-src/, connectors/<name>/{corpus,golden.yaml},
                           judge/labelled.yaml, reports/ (gitignored scratch),
                           baselines/<change>/ (committed eval summaries, named
                           <issue>-<variant>-run<N>-<pass|fail>.summary.json)
datamodel/                 YAML data model toolkit, own uv project; models/plumbline mirrors the Alembic schema (ADR 0004)
scripts/smoke.sh           full-stack smoke test
docs/adr/                  architecture decision records - why things are the way they are
docs/architecture/         overview.md: components, flows, boundary rules, data model
docs/guides/               backend, frontend and connector development guides
docs/get-started/, docs/run/  user documentation (install, configuration, privacy, troubleshooting)
docs/brand/                Plumbline logos and icons (source files; README has usage)
mkdocs.yml                 docs site config (MkDocs Material, reads docs/); docs-requirements.txt pins the tooling; netlify.toml deploys it
openspec/                  specs (living), changes (in flight), schemas (our workflow)
.claude/                   Claude Code skills, commands, hooks; launch.json (dev servers for Desktop preview)
Dockerfile                 one image: built UI + API
docker-compose.yml         db (pgvector) + app
```

## Workflow

**GitHub issues are the source of truth for work.** Every change starts as
an issue (feature or bug form in `.github/ISSUE_TEMPLATE/`), every OpenSpec
proposal starts with `Issue: #N`, and every PR says `Closes #N`. If scope
changes, the issue is updated, not just the code. Two loops share it:

```text
TRIAGE (lead)      issue #N --/rag-triage N--> preflight (gh issue view) -> explore
                   -> propose -> until tasks.md complete -> label status:ready-for-dev
DEVELOPER          /rag-quick N --> preflight (branch, status:in-progress)
                   -> [rag-plan -> approve -> rag-execute -> commit] x each task
                   -> rag-verify -> rag-pr (draft PR, Closes #N) -> human review + merge
                   -> /opsx:archive
```

Labels (`.github/labels.yml`, applied with `sh scripts/sync_labels.sh`)
carry the handoff:

| Group | Labels | Meaning |
| --- | --- | --- |
| `type:*` | feature, bug, chore, docs, refactor | what kind of work; issue and PR |
| `area:*` | backend, frontend, connector, evals, docs, infra | where it lands; issue and PR |
| `status:*` | needs-triage -> ready-for-dev -> in-progress; blocked | where the issue is in the loops; issues only |
| `answer-quality-change` | | can change answers (form "Yes", or triage finds a retrieval, prompting, ranking, chunking, model or judge change): an eval run is required before merge |
| `db-change` | | adds or changes an Alembic revision: update `datamodel/models/plumbline` in the same PR; the `plumbline-drift` CI job must pass |

1. **Tier.** `rag-standard` is the default (proposal -> design -> specs +
   eval-plan -> tasks -> verification). `rag-rapid` (proposal -> tasks ->
   verification) only when nothing touches retrieval, prompts, connectors,
   ingestion, auth/ACL, a public contract, or persistence. The proposal's
   Risk table justifies the tier; never downgrade to lighten the process.
2. **No change needed** for repo-internal work: CI, lint, `.claude/`,
   `openspec/schemas/`, dependency bumps, ADR-only edits. Ship as a
   `chore/` PR.
   A refactor of production code is not repo-internal: it gets a change, with
   the tier chosen by rule 1.
3. **One checkbox per loop.** A task that does not fit one plan/execute
   loop is split in `tasks.md`, not absorbed.
4. **Evals are evidence.** A change with Answer quality = yes ships an
   `eval-plan.md`, and its `verification.md` shows results against the
   baseline. A regression is a FAIL.
5. **ADRs** record decisions that outlive one change (`docs/adr/`,
   `NNNN-kebab-title.md`, Status: Proposed / Accepted / Superseded by NNNN).
   `design.md` links to them. An Accepted ADR is followed or superseded,
   never silently contradicted.
6. **Humans merge.** Enforced on `main` by `.github/rulesets/main.json`: PR + green CI, squash only, no force-push. Agents may draft commits and PRs; they never merge,
   force-push, or bypass checks.
7. **Docs move with the code.** A change that alters behaviour, a public
   contract, a boundary rule, or a command updates
   `docs/architecture/overview.md` and the matching guide in
   `docs/guides/` in the same PR. A change a user sees or sets (a setting,
   an install step, a screen, a message) also updates the user docs
   (`docs/index.md`, `docs/get-started/`, `docs/run/`) in the same PR.
   Docs describe what the code does; a rule
   the code breaks is a bug in one of them. A new Alembic revision also
   updates `datamodel/models/plumbline/` in the same PR; `plumbline-drift`
   fails otherwise (ADR 0004).

## Review

[REVIEW.md](REVIEW.md) is the checklist for every diff, by area
(backend, frontend, connectors). Reviewers, human or agent, use it.

## Data and safety rules

- No real user, customer, or production data in prompts, fixtures, eval
  sets, logs, or commits. Synthetic or public data only.
- No secrets in the repo. Reference environment variable names; commit
  `.env.example`, never `.env`.
- Open source: no internal URLs, org names, ticket keys, or
  non-public data anywhere in the repo, including commit messages.
- Unverified library or vendor behaviour is marked UNVERIFIED with how to
  confirm it, never asserted.

## Hooks

`.pre-commit-config.yaml` runs the fast checks (Ruff, oxlint, typos,
gitleaks, whitespace) on staged files. CI runs the same hooks on every
file, as the required `pre-commit` check. What each hook does:
[docs/guides/pre-commit.md](docs/guides/pre-commit.md).

- **Setup, once per clone:** `uvx pre-commit install` (installs the
  `pre-commit` and `commit-msg` hooks). `/rag-quick` stops if
  `.git/hooks/pre-commit` or `.git/hooks/commit-msg` is missing.
- **Commit messages:** the subject reads `type[(area)]: summary (#N)`, with
  type one of feat, fix, chore, refactor, docs, ci, test, perf, build,
  revert. The `commit-msg` hook rejects anything else, and the required
  `pr-title` CI check applies the same format to the PR title.
- **Before committing,** run `uvx pre-commit run --files <changed files>`.
  It catches problems early and avoids a loop of failed commits.
- **When a hook changes files,** the commit stops and the fixes stay in the
  working tree. Review them, stage them and commit again.
- **Never skip a hook, by flag or by `SKIP=`.** If a hook is wrong, fix the
  config in its own commit. `.claude/hooks/block-dangerous-git.mjs` denies
  the known bypasses.

## Commands

```bash
# backend (from backend/)
uv sync --extra ollama             # install, incl. the Ollama provider
uv run ruff check . && uv run ruff format --check .
uv run pytest                      # db tests skip if Postgres is down
uv run pytest -n auto              # parallel, as CI

# frontend (from frontend/)
npm run lint && npm run build
npm test

# stack (from repo root)
docker compose up -d db            # Postgres + pgvector for dev and tests
# 5432 taken (another worktree)? Set POSTGRES_PORT=5434 in .env, and export
# DATABASE_URL=postgresql://plumbline:plumbline@127.0.0.1:5434/plumbline in the shell.
# .env alone does not move the tests, Alembic or the eval CLI.
docker compose up --build          # full app on :8000, builds your code (plain `up` pulls the image)
sh scripts/smoke.sh                # health, one upload, one chat
sh scripts/sync_labels.sh          # create/update GitHub labels from .github/labels.yml

# evals (from backend/; needs model env vars, see README)
uv run plumbline-eval [--connectors pdf] [--sample N]

# fixture corpus (from repo root, after editing evals/corpus-src/)
uv run --no-project --with reportlab --with python-docx python evals/generate_corpus.py

# datamodel (from datamodel/; see datamodel/README.md)
uv sync
make validate test                 # CI gate; Postgres tests need DATAMODEL_TEST_DATABASE_URL
make validate MODEL=models/plumbline   # any target takes MODEL= (default models/plumbline)
PYTHONPATH=tools uv run python tools/validate.py   # without make; same for ddl, explorer
uv run pytest -q -rs

# docs site (from repo root; tooling in docs-requirements.txt, see docs/guides/docs-site.md)
pip install -r docs-requirements.txt
mkdocs build --strict           # CI gate; a broken link fails it

# openspec
openspec list                      # active changes
openspec schema validate <name>    # after editing a schema
openspec validate --all            # before opening a PR

# GitHub (repo admin, from repo root; re-run after editing the files)
sh scripts/apply_rulesets.sh       # branch ruleset for main + squash-only merging
```

Writing or running backend tests: read the [testing guide](docs/guides/backend-development-guide.md#8-testing) first.

**Windows.** If a command fails with the error shown, use the alternative:

| Command | Error | Use instead |
| --- | --- | --- |
| `npm test` (in `frontend/`) | `Vitest failed to find the current suite` on every file | Run from an upper-case drive path (`D:\...`, not `/d/...`) |
| `uv run pytest` (in `backend/`) | `uv trampoline failed to canonicalize script path` | `uv run python -m pytest` |
