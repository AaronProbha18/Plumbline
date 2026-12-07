Issue: #154

Depends on #136 (merged). Screenshots wait for #147 (welcome screen) and, if it is close, #156 (startup sweep), so the one capture matches the code.

## Why

After #136 the docs site explains how to install and host Plumbline, but not how to use it, and no page shows the app.

## What Changes

- **Get started**: *Your first answer* (samples or an upload, ending with a cited answer) and *Choosing a model* ("tested on" two machines: the 16 GB M1 with `llama3.1:8b`, and a CPU-only Windows laptop with `qwen2.5:1.5b` for development; it says the wider benchmark has not landed). The one-command-install issue (#135) gains a criterion to update the page with its benchmark.
- **Use Plumbline** (new tab between Get started and Run it, `docs/use/`): Asking questions and reading citations · Documents and collections · Saved conversations · Unanswered questions (dismiss, re-check) · The quality page · Giving feedback. Each covers the feature as it works at the commit the PR is based on; starter questions only if #147 has merged.
- **Home**: a fourth card, *Use Plumbline*, and one screenshot.
- **`scripts/capture_screenshots.py`** (local only, not in CI, standard library plus headless Chrome via the same command-line mechanism and `chrome()` lookup as `scripts/check_contrast.py`): sets up one app state (a fresh database, the sample documents, one collection, a few saved conversations made through the API, one dismissed unanswered question), then captures each listed URL at a fixed window size in light and dark into `docs/assets/screens/{name}-{light,dark}.png`. Pages show both through Material's `#only-light` / `#only-dark` image suffixes.
- **Docs-site guide**: how to re-take the screenshots (one command), and that they use only the synthetic samples.

## Confirmed Low-Risk

Documentation, images and a local script. No application code, API, persistence, retrieval, prompt or model change. Answer quality: No.

## Impact

- `mkdocs.yml` (Use Plumbline tab), `docs/index.md`, `docs/get-started/{index,first-answer,choosing-a-model}.md`, `docs/use/*.md`, `docs/assets/screens/*.png`
- `scripts/capture_screenshots.py`, `scripts/check_contrast.py`, `docs/guides/docs-site.md`, `docs/stylesheets/extra.css`

## Open Questions

- The **Regenerate** button under each answer is not documented: how a regenerated answer is recorded (history, Unanswered, feedback) is not verified. Document it once confirmed.
