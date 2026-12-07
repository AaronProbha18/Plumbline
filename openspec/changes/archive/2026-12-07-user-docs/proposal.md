Issue: #136

## Why

The docs site is written only for contributors. Someone who wants to install, configure and host Plumbline finds no install page, no settings reference and no troubleshooting; the README carries a partial manual instead (its settings table misses three variables).

## What Changes

- **Navigation** (`mkdocs.yml`): tabs Home · Get started · Run it · Develop. The existing guides, overview and ADRs keep their paths and move under *Develop* in the nav only. New pages go in new folders (`docs/get-started/`, `docs/run/`). *Use Plumbline*, *Your first answer*, *Choosing a model* and all screenshots are #154.
- **Home** (`docs/index.md`): what Plumbline is, who it is for, how trust works (it cites or refuses), a link to *Install* above the fold, no developer links there. No screenshot (#154).
- **Get started › Install**: today's steps (clone, `.env`, models, `docker compose up --build`), ending with Plumbline answering a question, and a short "What changes later" note naming the steps that a published image and a one-command install will replace (no issue numbers on user pages; #134 and #135 carry criteria to update it).
- **Run it**: *Configuration* (every variable once, default and purpose; `PLUMBLINE_UI_DIR` and `PLUMBLINE_SAMPLES_DIR` marked "set by the image; you don't set it"); *Model providers*; *Upgrading*; *Your data*; *Privacy*; *Troubleshooting*; *Showing eval results* (the 0.80 bar, a link to `evals/README.md` in the repo, the `docker-compose.override.yml` with the create-the-file-first warning, and what "config differs" means).
- **Settings coverage test** (backend): every `PLUMBLINE_*` name and `DATABASE_URL` read in `backend/src` or `backend/migrations` has exactly one row in the Configuration table, and the table has no row for a name the code does not read.
- **README**: keeps name, badges, description, how trust works and the 0.80 gate in one sentence; *Quickstart* (models, settings table, embedding warning) becomes a short *Install* pointer to the site; *Other providers* becomes a pointer to *Model providers*; *Development* stays and points to *Develop*.
- **Rules**: `docs/guides/docs-site.md` describes the new navigation and that user pages are written for non-developers; REVIEW.md asks whether user docs changed with a user-visible change; AGENTS.md's "Docs move with the code" covers user docs.

## Confirmed Low-Risk

Documentation and one test. No application code, API, persistence, retrieval, prompt or model change. Existing doc URLs do not change, so no redirects.

## Impact

- `mkdocs.yml`, `docs/index.md`, new `docs/get-started/install.md`, new `docs/run/*.md`
- `backend/tests/test_settings_docs.py` (new)
- `README.md`, `REVIEW.md`, `AGENTS.md`, `docs/guides/docs-site.md`
