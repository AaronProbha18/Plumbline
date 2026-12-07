## Task
4.1 `docs/architecture/overview.md` (the job, the endpoint, the two tables) and the `background-jobs` spec's job list. Privacy sentence: on #136's privacy page if it has landed, otherwise as a comment on #136 for its page. `python scripts/check_links.py` passes.

## Scope
- Guides read: `docs/guides/docs-site.md`, `design.md`, both delta specs.
- `docs/architecture/overview.md`: diagram line and nodes, "where things live" row, ingest and samples flow steps (submit), a new "Starter questions" flow, the `jobs.kind` text, and two table rows.
- `background-jobs` job list: already in this change's delta spec (`specs/background-jobs/spec.md`, "Job kinds"); the main spec is updated when the change is synced or archived, so nothing to edit here.
- Privacy sentence: no privacy page exists in the repo (#136 has not landed), so no repo edit; the comment text for #136 goes in the final report, not posted from here.

## Not in scope
- A GitHub comment on #136; the main `openspec/specs` (sync at archive).

## Files
| File | Change |
| --- | --- |
| `docs/architecture/overview.md` | as above |

## Tests
- `python scripts/check_links.py`; `mkdocs build --strict` (installed) into a scratch dir.

## Checks to run
- `python scripts/check_links.py`, `mkdocs build --strict -d <scratch>`, `uvx pre-commit run --files <changed files>`

## Risks / Questions
- None.
