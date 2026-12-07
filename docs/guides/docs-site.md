# Docs site

This site is built from `docs/` with MkDocs and the Material theme, so a
change to code and docs lands in one PR.

```bash
# from the repo root
python -m venv .venv-docs && . .venv-docs/bin/activate   # Scripts\activate on Windows
pip install -r docs-requirements.txt
mkdocs serve                  # live preview on :8000
mkdocs build --strict         # what CI runs; a broken link fails it
```

- Navigation is the explicit `nav` tree in `mkdocs.yml`. A new page needs an entry there.
- The tabs are Home, Get started, Use Plumbline, Run it and Develop. Home, `docs/get-started/`, `docs/use/` and `docs/run/` are for people who install and host Plumbline. *Develop* holds the guides, the architecture overview and the decisions, which are for contributors and keep their paths under `docs/guides/`, `docs/architecture/` and `docs/adr/`.
- User pages (`docs/index.md`, `docs/get-started/`, `docs/use/`, `docs/run/`) are written for someone who isn't a developer: tasks first, plain words, no internal module names or issue numbers, and only features that have shipped.
- Screenshots on user pages come only from the synthetic sample documents.
- To re-take them, start Plumbline on a fresh database with a working chat model and run `python scripts/capture_screenshots.py [base_url]` from the repo root. It is local only (it needs Chrome, Chromium or Edge and is not run in CI). It refuses to run if the database holds anything but the samples and what it creates itself, then writes `docs/assets/screens/{chat,answer,documents,unanswered,connectors}-{light,dark}.png`. Check each image before committing it. Pages show them with Material's `#only-light` and `#only-dark` suffixes.
- Every setting the backend reads has one row in `docs/run/configuration.md`; `backend/tests/test_settings_docs.py` fails when one is missing or listed twice.
- Tooling is pinned in `docs-requirements.txt` and is not in the runtime image.
- Look and feel uses only Material's own features, set in `mkdocs.yml`: sticky tabs, section `index.md` pages, previous/next links, a table of contents that follows the scroll, search highlighting, an edit link on each page, content tabs that stay in step across pages, and copy buttons on code. Markdown extensions: admonitions (`!!! warning` for data loss, `!!! tip` for shortcuts), tabs (`=== "macOS"`), key markup (`++ctrl+c++`), attribute lists and Markdown inside HTML (the Home cards).
- Pages must request nothing from another host. The font is self-hosted: IBM Plex Sans, under the SIL Open Font License 1.1, in `docs/assets/fonts/` with its licence text (`OFL.txt`), and `theme.font` is `false`.
- There is no `repo_url`, because Material would then call `api.github.com` in every reader's browser. `edit_uri` is a full URL instead, and the repo link is a plain footer link (`extra.social`), which fetches nothing.
- Mermaid is not enabled, because Material would load it from `unpkg.com`.
- After `mkdocs build --strict`, `python scripts/check_external_hosts.py` fails on any URL the browser would load from another host. The few strings in Material's own scripts that it lets through are listed in the script, each with the reason it is never reached.
- The two diagrams are drawn with Mermaid and committed as `docs/assets/diagrams/<name>.svg` next to `<name>.mmd`; each `.mmd` has a `%% Regenerate:` comment with the command that regenerates the SVG. Use plain rectangles and hexagons (rounded shapes make the SVG tens of times larger). Each SVG has its own light background so it reads in both colour schemes.
- `python scripts/check_contrast.py` (needs Chrome or Edge; not run in CI) checks that text and links have at least 4.5:1 contrast in both colour schemes on every page of the built site (or on the pages you name). Run it after changing `docs/stylesheets/extra.css` or adding a kind of page.
- The 404 page is the theme template override `docs/overrides/404.html`: MkDocs builds `404.html` only from the theme template, so a `docs/404.md` would not be served for missing pages.
- Netlify builds `main` and posts a deploy preview on each PR (`netlify.toml`).
- Netlify skips a build when a push changes none of `docs/`, `mkdocs.yml`, `docs-requirements.txt` or `netlify.toml`.
