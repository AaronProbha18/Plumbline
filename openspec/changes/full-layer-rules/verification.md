## Checks Run

Run in `D:/PROJECTS/plumbline-102` on branch `refactor/102-full-layer-rules`. Postgres was the dev container already running on `localhost:5432` (the suite creates and drops its own throwaway database).

- `uv sync --locked --extra ollama` (in `backend/`) -> ok.
- `uv run ruff check .` -> All checks passed.
- `uv run ruff format --check .` -> 164 files already formatted.
- `uv run python -m pytest -q -rs` -> 829 passed, 1 skipped in 126 s. The skip is `tests/test_models.py:67`, which needs Ollama on localhost:11434. No db test skipped.
- `uv run python -m pytest tests/test_boundaries_evidence.py -q` -> 27 passed in 0.52 s wall (about 0.3 s of the suite's 126 s). The evidence adds well under a second, not minutes.
- `uvx pre-commit run --from-ref origin/refactor/99-retriever-protocol --to-ref HEAD` -> every hook that applied passed (trailing whitespace, end of files, mixed line ending, merge conflicts, yaml, large files, typos, secrets, ruff check, ruff format). oxlint and json/toml had no files.
- `openspec validate full-layer-rules` -> valid.
- `openspec validate --all` -> 26 passed, 0 failed.
- `git diff --stat HEAD~3 -- backend/src` -> empty; `git status --porcelain` clean after the run. The evidence test never writes to `src/`.
- Task 3.2 (docs only, after review): `python scripts/check_links.py` -> links ok (434 files); `mkdocs build --strict` -> built, no warnings as errors. The suite run above (`829 passed`) predates this markdown edit and still covers all the code; it was not re-run.
- After #99 squash-merged, the branch was rebased onto `origin/main` (no conflicts; diff vs `main` is this change's 9 files). On the rebased tree: `ruff check .` passed, `ruff format --check .` 165 files formatted, `uv run python -m pytest -q -rs` -> 832 passed, 1 skipped (Ollama-only `test_models.py:67`), `check_links.py` links ok (439 files), `openspec validate --all` 26 passed. This run, not the earlier 829, is the one that covers the tree that merges.

## Confirms

- Every layer row of ADR 0005 (`core`, `ingest`, `answering`, features, `infra`), the composition-root rule for `infra` and the root-file allowlist (`models.py`, `db.py`, `model_status.py`, #182) are tested in `test_boundaries.py`; the suite passes on this tree. Each failure message names the file and the import.
- `test_boundaries_evidence.py` shows each rule failing with its message on a bad edit to a copy of the package: #96's 15 cases (cases tied to the removed `LEGACY_SERVICE_IMPORTS` entries rebuilt with synthetic entries), one per new layer-row test, one for core, one for the root allowlist, and a `cli.py` case (an `infra` import passes in `cli.py`, still fails in a `service.py`).
- `docs/architecture/overview.md` "Boundary rules" lists the layer, composition-root, root-file and evidence rules; the backend guide notes the `cli.py` exception.
- ADR 0005 has the dated amendment line; the original composition-root sentence is unchanged.
- All boundary tests read files only through the module-level `PKG`.
- Tests and one ADR line only; no production code, API, persistence, retrieval or prompt change. Answer quality: no eval needed (no `answer-quality-change` label). No `db-change`.
- Stacked base is #99's branch (`refactor/99-retriever-protocol`). The rebase onto `main` is pending until #99 merges; it is done once by the maintainer before this PR is marked ready.

## Deviation

- `test_no_feature_file_imports_infra` now skips `cli.py` (ADR 0005 names it a composition root), and the core test's failure message now names the file and the import. Both are one-line changes in `test_boundaries.py`, approved during the run.
- Task 3.1 was run as this verification rather than before it.
- Verdict: PASS.
