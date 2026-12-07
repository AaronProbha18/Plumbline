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
- The tabs are Home, Get started, Run it and Develop. Home, `docs/get-started/` and `docs/run/` are for people who install and host Plumbline. *Develop* holds the guides, the architecture overview and the decisions, which are for contributors and keep their paths under `docs/guides/`, `docs/architecture/` and `docs/adr/`.
- User pages (`docs/index.md`, `docs/get-started/`, `docs/run/`) are written for someone who isn't a developer: tasks first, plain words, no internal module names or issue numbers, and only features that have shipped.
- Screenshots on user pages come only from the synthetic sample documents, never real data.
- Every setting the backend reads has one row in `docs/run/configuration.md`; `backend/tests/test_settings_docs.py` fails when one is missing or listed twice.
- Tooling is pinned in `docs-requirements.txt` and is not in the runtime image.
- Netlify builds `main` and posts a deploy preview on each PR (`netlify.toml`).
- Netlify skips a build when a push changes none of `docs/`, `mkdocs.yml`, `docs-requirements.txt` or `netlify.toml`.
