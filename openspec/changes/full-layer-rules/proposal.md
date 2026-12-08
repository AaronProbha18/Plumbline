Issue: #102

Stacked on #99 (branch `refactor/99-retriever-protocol`). Last step of "Plumbline Backend LLD: Package Structure for Scale" (migration step 9).

## Why

Each migration step added its own boundary rules, but nothing checks ADR 0005's full import table in one place, and the rule evidence for each feature was proved by hand (temporary bad imports, a run, a revert) and redone after every rebase.

## What Changes

- **`test_boundaries.py` enforces every layer row of ADR 0005** (extending the hand-written test; no `import-linter`): `core` imports nothing else from `plumbline`; `ingest` only `core` and `connectors`; `answering` only `core`; features only `core`, `ingest`, `answering` and other features' `service`; `infra` only `core`; and only the composition roots import `infra`. Each failure names the file and the forbidden import.
- **Composition roots:** `api/app.py`, `api/deps.py`, `evals/runner.py` and feature `cli.py` files. ADR 0005 gets a dated amendment line: "2026-12: `api/deps.py` added as a composition root; it builds the per-request retriever (#99)." The original sentence stays.
- **Root files:** a named, temporary allowlist of `models.py`, `db.py` and `model_status.py` at the package root, commented with #182, which moves them. The `#102` legacy entry for `features/system/routes.py` → `plumbline.model_status` stays until #182.
- **Permanent rule evidence:** one parametrized test copies `src/plumbline` to `tmp_path`, applies each deliberate bad edit there (never to the real files), monkeypatches `PKG` (and the `LEGACY_*` dicts for allowlist cases), and asserts the expected boundary test fails with the expected message. The 15 cases from #96's comment on #102, generalised per rule and rebuilt against the tree after #99, plus one case per new layer-row test.

## Confirmed Low-Risk

Tests and one ADR line. No production code, API, persistence, retrieval or prompt change. Answer quality: No.

## Impact

- `backend/tests/test_boundaries.py`, a new `backend/tests/test_boundaries_evidence.py`
- `docs/adr/0005-backend-feature-packages.md` (one amendment line)

## Stacking

This branch starts from #99's branch. #99 is squash-merged, so after it lands this branch's base is not on `main`: it is rebased onto `main` once, force-pushed by the maintainer, before it is marked ready. Never merge it into #99's branch.
