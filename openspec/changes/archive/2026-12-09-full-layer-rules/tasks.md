## 1. Layer rules

- [x] 1.1 Confirm every boundary test reads files only through the module-level `PKG` (record any that don't; route them through `PKG` first). Add one test per ADR 0005 layer row (`core`, `ingest`, `answering`, features, `infra`) and the composition-root rule for `infra` (`api/app.py`, `api/deps.py`, `evals/runner.py`, feature `cli.py`); each failure message names the file and the import. Add the named root-file allowlist (`models.py`, `db.py`, `model_status.py`, comment naming #182). Add the dated amendment line to ADR 0005. Test: the suite passes on this tree; each new test shown failing once by hand.

## 2. Permanent evidence

- [x] 2.1 `tests/test_boundaries_evidence.py`: one parametrized test; each case copies `src/plumbline` to `tmp_path`, applies its bad edit to the copy, monkeypatches `PKG` (and `LEGACY_SERVICE_IMPORTS` / `LEGACY_ROUTE_IMPORTS` for allowlist cases), calls the named boundary test, and asserts `AssertionError` with the expected message. Cases: #96's 15, generalised per rule and rebuilt for the tree after #99 (cases tied to entries #99 removed are replaced by their nearest live equivalent), plus one per layer-row test from 1.1 and one for the root-file allowlist. Keep it fast: copy the package once per session (session-scoped fixture) and have each case restore the one file it edited (or copy only the files its rule reads); it should add seconds, not minutes. Test: all cases pass; `git status` shows no change to `src/` after the run; the added suite time is recorded in `verification.md`.

## 3. Verify

- [x] 3.2 Docs: list the enforced layer, composition-root, root-file and evidence rules under "Boundary rules" in `docs/architecture/overview.md` (one line each, pointing to ADR 0005); fix the backend guide's "A feature never imports `infra`" for `cli.py`. Test: `check_links.py` and `mkdocs build --strict` pass.

- [x] 3.1 Full backend suite (db up, `uv sync --locked --extra ollama`), ruff, pre-commit. Record in `verification.md`, including that the stacked base is #99's branch and the rebase onto `main` is pending until #99 merges.
