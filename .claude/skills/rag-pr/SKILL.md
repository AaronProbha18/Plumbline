---
name: rag-pr
description: Prepare a draft pull request for an issue's branch from the PR template, the issue, verification.md and the diff; create it with gh only after approval. Use at the end of /rag-quick, or when the user says "prepare the PR for issue N".
allowed-tools: Bash(gh:*), Bash(git:*), Bash(openspec:*), Read, Grep, Glob, Write
---

Draft the PR for ONE issue. The issue stays the source of truth: the PR
closes it and says how each acceptance criterion was met.

**Input**: an issue number, e.g. `/rag-pr 42`.

## Steps

1. **Gather**
   - `gh issue view <N> --json number,title,body,url`.
   - The change linked by `Issue: #<N>` and its `verification.md`. For a
     rag-standard change, stop if the verdict isn't PASS. For a chore,
     record the checks that were run in this session.
   - `git log --oneline origin/main..HEAD` and `git diff --stat origin/main...HEAD`.
2. **Draft** the body from `.github/pull_request_template.md`:
   - `Closes #<N>` and the change path.
   - "What and why": 2-4 sentences, in terms of the issue's outcome.
   - "Verification": commands and results copied from `verification.md`.
     Never claim a check that wasn't run.
   - "Review": the `rag-review` verdict, the finding count and how many
     were fixed, or "not run". If the user proceeded past `CHANGES`, say so.
   - For each acceptance criterion in the issue: the test that covers it,
     or "not covered" and why.
   - Tick only checklist items that are actually true; leave the rest
     unticked with a note.
   - Title: `<type>: <issue title> (#<N>)` (`<type>` is feat, fix, chore, docs or refactor).
3. **Show** the title and body to the user and wait for approval or edits.
4. **Create or update** on approval, as one publishing chain (below):
   `git push -u origin HEAD`. If triage already opened a draft PR from this
   branch, update it: `gh pr edit <PR> --title "<title>" --body-file
   <tmpfile> --add-label <labels>`. Otherwise
   `gh pr create --draft --title "<title>" --body-file <tmpfile> --base main
   --label <labels>`. Either way, copy the issue's `type:*`, `area:*` and
   `answer-quality-change` and `db-change` labels (never `status:*`, which
   tracks the issue, not the PR). Report the PR URL. Then `bash scripts/board.sh <N> "In Review"`.
   - `answer-quality-change` PRs: the body's eval line must hold real
     results. If it says "n/a", stop and say why that's wrong.
5. Suggest commenting the PR link on the issue. Do it only on approval.

## Guardrails

- Draft PRs only. Never mark one ready, merge, or close the issue.
- Never pushes or posts without approval in this session.
- Stop at the first failed command: run every push, PR, issue and board step as a publishing chain (below). A rejected push never leads to a PR edit or a board move.
- Rebase a branch only on a real conflict, and say so first. PRs are squash-merged, so being behind `main` does not matter, and a rebase forces a force-push.
- No secrets, real personal data, internal URLs or org names in the title,
  body or commits.

## Publishing chains

Every skill that pushes or changes GitHub (`rag-pr`, `rag-triage` step 6,
`rag-quick` step 1) uses this pattern. Copy it; don't rewrite it.

The Bash tool's own shell **ignores `set -e`** (`set -e; false; echo after`
prints `after`), so the chain must run as its own `bash` process, whatever
the session's shell is:

```bash
bash -c 'set -euo pipefail
git fetch origin
test -z "$(git rev-list HEAD..origin/<branch> 2>/dev/null)"   # refuse if origin has commits HEAD lacks
git push -u origin <branch>
test "$(git rev-parse HEAD)" = "$(git rev-parse origin/<branch>)"
gh pr create --draft ...   # or gh pr edit
gh issue edit <N> --remove-label <old status:*> --add-label <new status:*>
bash scripts/board.sh <N> "<column>"'
```

- Run it through `bash -c` (or `bash script.sh`) with `set -euo pipefail`. A `&&` chain of single commands also works; a multi-line script in the Bash tool's own shell does not.
- Order: fetch and compare, push, check the upstream, PR, issue, board. Nothing changes on GitHub until the push is confirmed. Chains without a push (labels and board only) start at the PR or issue step.
- Never pipe a command whose exit status matters into `tail`, `head` or `grep`: the filter's status replaces it. Trim output in a separate step if needed.
- A step that may already be done (a label set, a PR open) checks first instead of failing, so a re-run doesn't stop halfway.
- Dry runs push only to a throwaway remote (a local `git init --bare` repo), never to a live branch.
- PowerShell: check `$LASTEXITCODE` after each native command. `&&` is missing in Windows PowerShell 5.1, and `$ErrorActionPreference = 'Stop'` ignores native commands unless `$PSNativeCommandUseErrorActionPreference = $true`.
