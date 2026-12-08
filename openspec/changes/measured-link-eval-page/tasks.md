## 1. Link

- [ ] 1.1 `ConnectorsPage.tsx`: `MEASURED_URL = \`${DOCS_URL}run/eval-results/\``. `ConnectorsPage.test.tsx`: assert the full URL `https://plumbline-docs.netlify.app/run/eval-results/`, keeping the `target="_blank"` and `rel="noreferrer"` assertions. Add a guard test (frontend, `node:fs` as in `design-tokens.test.ts`) that loops over every rendered link starting with `DOCS_URL`: strip it, map `<path>/` to `docs/<path>.md` (today `run/eval-results.md` and `guides/connector-development-guide.md`), assert the file exists. Show it failing with the path changed to a missing page. Test: `npm test` in `frontend/` (if a DOM test times out (#151), re-run once and note it in `verification.md`; don't fix #151 here).

## 2. Verify

- [ ] 2.1 `python scripts/check_links.py`, frontend lint and tests, `openspec validate`. Manual: on the Connectors page, click "How it's measured"; *Showing eval results* opens in a new tab. Record in `verification.md`.
