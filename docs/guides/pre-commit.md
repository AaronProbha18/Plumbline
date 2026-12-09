# Pre-commit hooks

The fast checks run on staged files at commit time, so lint, format and
spelling problems stop on your machine instead of in CI.

```bash
# once per clone, from the repo root (needs uv; nothing to install globally)
uvx pre-commit install
```

For the frontend hook, run `npm install` in `frontend/` once.

## What runs

| Hook | Checks | Files |
| --- | --- | --- |
| `ruff check --fix` | lint, with fixes | `{backend,datamodel,evals,scripts}/**/*.py` |
| `ruff format` | formatting | `{backend,datamodel,evals,scripts}/**/*.py` |
| `oxlint` | frontend lint | `frontend/` scripts |
| `typos` | spelling, using `.typos.toml` | all |
| `gitleaks` | secrets in the staged changes | all |
| `trailing-whitespace`, `end-of-file-fixer` | stray whitespace, final newline | all but the exclude list |
| `mixed-line-ending` | CRLF in the commit (report only; `.gitattributes` owns line endings) | all but the exclude list |
| `check-yaml`, `check-json`, `check-toml`, `check-merge-conflict` | valid syntax, no conflict markers | matching files |
| `check-added-large-files` | files over 1 MB | all |
| `baseline-name` | summary named `<issue>-<variant>-run<N>-<pass\|fail>.summary.json` | `evals/baselines/*/*.summary.json` |
| `commit message` | subject reads `type[(area)]: summary (#N)` | the commit message |

The Ruff hooks run `uv run --project backend`, so they use the version
locked in `backend/uv.lock`, the one CI uses.

The fixers skip byte-sensitive files: test fixtures, the eval corpus and
golden sets, archived OpenSpec changes and `.env.example`. The list is the
`exclude:` on the first hook in `.pre-commit-config.yaml`.

Tests, `mkdocs build`, `openspec validate`, the link check and the Docker
build are not hooks. They run in CI.

## Commit messages

The subject reads `type[(area)]: summary (#N)`, for example
`fix(api): reject empty queries (#42)`. The type is one of `feat`, `fix`,
`chore`, `refactor`, `docs`, `ci`, `test`, `perf`, `build`, `revert`. Merge,
revert and `fixup!` commits that git writes itself are allowed.
`uvx pre-commit install` sets up this hook along with the others.
The PR title uses the same format, because squash merge makes it the commit
on `main`. The required `pr-title` check fails otherwise, and re-runs when
you edit the title.

## When a hook changes files

The commit stops and the fixes are left in your working tree. Review them,
stage them and commit again. To check before committing:

```bash
uvx pre-commit run --files <the files you changed>
```

## Skipping a hook

If a hook is wrong, fix `.pre-commit-config.yaml` in its own commit instead of skipping it.
CI runs `pre-commit run --all-files` as a required check, so a skipped hook
fails there instead.
