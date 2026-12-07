## Checks Run

Run in this session on `feat/136-user-docs` at `bbb3e90`.

- `uv run ruff check .` (backend) -> All checks passed
- `uv run ruff format --check .` (backend) -> 144 files already formatted
- `uv run python -m pytest -q` (backend) -> 386 passed, 243 skipped (db and llm markers: no Postgres or Ollama run here)
- `uv run python -m pytest tests/test_settings_docs.py -q` -> 1 passed (not skipped)
- `mkdocs build --strict` -> built, no warnings
- `python scripts/check_links.py` -> links ok (390 files)
- `uvx pre-commit run --all-files` -> all hooks passed (typos, gitleaks, large-file, ruff, oxlint, whitespace)
- `python scripts/check_external_hosts.py` -> "no external hosts loaded"; the allowed strings in Material's own scripts (`unpkg.com/mermaid`, `unpkg.com/resize-observer-polyfill`, `api.github.com`) are printed with their reasons
- `python scripts/check_contrast.py` (headless Chrome, both schemes: Home, Configuration, Install, Troubleshooting, 404) -> contrast ok; lowest ratio is the footer copyright, 4.53 light / 4.54 dark
- Phone and desktop width (headless Chrome, page in an iframe, `scrollWidth` vs `clientWidth`) -> Home and Configuration, 390 px and 1280 px: scrollWidth equals clientWidth in every case (375 and 1265; the difference from the window width is the scrollbar), so no horizontal scroll
- `openspec validate user-docs` -> valid; `openspec validate --all` -> 24 passed, 0 failed
- Forbidden strings (`features/`, `plumbline.`, `#\d+`, `OQ-`) in `docs/index.md`, `docs/get-started/`, `docs/run/` -> no matches (re-run now). The only images on those pages are the two committed diagrams under `assets/diagrams/` (not screenshots).

Recorded during implementation, not re-run now:

- Task 1.1: the built file lists for `guides/`, `architecture/` and `adr/` are identical before and after (11 files).
- Task 2.2: with the `PLUMBLINE_DB_POOL_MIN` row removed, `test_settings_docs.py` failed (`missing from the table; assert ['PLUMBLINE_DB_POOL_MIN'] == []`); with the row restored it passed.
- Task 4.1: with a Google Fonts stylesheet temporarily added via `extra_css`, `check_external_hosts.py` failed on every page (`<link rel=stylesheet> href -> https://fonts.googleapis.com/css?family=Roboto`); after removal it passed.
- Task 4.5: screenshots of Home at both widths and both schemes were saved to the scratchpad, none in the repo.

Not run:

- Frontend lint, build and tests: no frontend file changed.
- Eval: the change cannot affect answers (no `answer-quality-change` label).
- Drift check: no Alembic revision (no `db-change` label).
- Old browsers, Safari and Firefox; whether the 404 search label moves focus into the search box.
- The backup and restore commands through the full compose stack and the app (the dump and restore were tried on throwaway pgvector containers only).
- The compose override behaviour (`docker-compose.override.yml` read automatically; `environment` over `env_file`): UNVERIFIED, confirm by running the override from *Showing eval results* on a stack.

## Confirms

- The nav is Home, Get started, Run it, Develop with existing guide, architecture and ADR paths unchanged (file lists identical, link check passes, no redirects).
- Home is a landing page with a hero, Install and How it works buttons, three cards and no screenshot; it has no developer links above the fold.
- Install, Configuration, Model providers, Upgrading, Your data, Privacy, Troubleshooting and Showing eval results exist and build; the README no longer carries the settings table, the `ollama pull` step or the provider instructions, and points to the site.
- The settings coverage test ties the Configuration table to the names the backend and `docker-compose.yml` read (15 names, once each).
- The built site makes no request to an external host for fonts, scripts or styles (script above); Plex Sans is served from `docs/assets/fonts/` with its OFL text. The header repo link was dropped to avoid the `api.github.com` call and the repo link is a plain footer link (`extra.social`).
- Text and links meet 4.5:1 in both colour schemes on the pages checked.
- `docs/guides/docs-site.md`, REVIEW.md and AGENTS.md (rule 7 and the Layout block) cover the user docs.

## Deviation

- The 404 page is a theme override (`docs/overrides/404.html`), not `docs/404.md`: MkDocs always writes `404.html` from the theme, so a `404.md` would never be served. Task 4.6 was reworded to match (approved).
- Mermaid is not enabled; the two diagrams are committed SVGs (26 KB and 29 KB) with their `.mmd` source (approved).
- `repo_url` and `repo_name` are not set (Material would call `api.github.com` for every reader); the "Edit this page" action uses a full `edit_uri` (approved).
- The contrast and external-host checks are scripts that need a built site and Chrome; they are not in CI.
- Starter questions are not on the Privacy page because #144 has not merged.
- Follow-up opened: #158 (an empty `PLUMBLINE_EVAL_SUMMARY` in `.env.example` becomes `Path("")`).

**Verdict: PASS**
