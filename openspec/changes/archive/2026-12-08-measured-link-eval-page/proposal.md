Issue: #155

Depends on #136 (merged), which added *Run it › Showing eval results* (`docs/run/eval-results.md`).

## Why

The Connectors page's "How it's measured" link opens the contributor architecture overview, which is written for developers, not people using Plumbline.

## What Changes

- `MEASURED_URL` in `frontend/src/connectors/ConnectorsPage.tsx` becomes `${DOCS_URL}run/eval-results/`. `DOCS_URL` is the constant `'https://plumbline-docs.netlify.app/'` (`frontend/src/lib/docsSite.ts`), which ends in `/`, so the join is safe.
- The existing test asserts the full URL `https://plumbline-docs.netlify.app/run/eval-results/`, still with `target="_blank"` and `rel="noreferrer"`.
- A guard test maps every docs link on the page back to its Markdown file (`docs/run/eval-results.md`, `docs/guides/connector-development-guide.md`) and asserts it exists, so a renamed or moved page fails CI instead of a 404 reaching users (the same pattern as #163's `dev-proxy.json` check).
- The connectors-page spec's "How it's measured" scenario names the new page.

## Confirmed Low-Risk

One link and its tests. No retrieval, prompt, API, persistence or connector change. Answer quality: No.

## Impact

- `frontend/src/connectors/ConnectorsPage.tsx`, `frontend/src/connectors/ConnectorsPage.test.tsx`
- `openspec/specs/connectors-page/spec.md` (via the delta)
