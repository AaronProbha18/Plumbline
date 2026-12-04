## Task
1.1 Check the licenses of pdfplumber and every package it adds (pdfminer.six, pypdfium2, others in the lock diff); record them in `verification.md`. Stop and report if any is copyleft.

## Scope
- Resolve pdfplumber's dependency set for the Docker image platforms (Linux, `python:3.13-slim`): `uv pip compile --python-platform x86_64-manylinux_2_28` and `aarch64-manylinux_2_28`, from a requirements input outside the repo. `backend/pyproject.toml` and `uv.lock` stay untouched (the real add is task 3.2).
- Install the resolved set in a throwaway venv to read each package's license from installed metadata; cross-check PyPI where ambiguous.
- `pypdfium2` (if present) bundles the PDFium binary: read its bundled license files too, not only package metadata.
- Create `verification.md` with a "Licenses" section: package, version, license, source, verdict, per platform.
- Stop rule. **Stop:** GPL, AGPL, any non-open-source license, or an unclear license. **Allowed:** permissive (MIT, BSD, Apache-2.0, HPND, ...) and LGPL as a normal library (as `psycopg`, accepted in #100).
- Guides read: backend and connector development guides.

## Not in scope
- Adding pdfplumber to `pyproject.toml`/`uv.lock` or removing pypdf (task 3.2).
- Licenses of packages already in the lock.
- Any code change.

## Files
| File | Change |
| --- | --- |
| `openspec/changes/pdf-table-rows/verification.md` | New: Licenses section with the table and verdict |

## Tests
- No code. Evidence is the table in `verification.md`; every row has a version and a license read from package metadata (design.md's "believed MIT / Apache" is only a hypothesis, to be confirmed or refuted).

## Checks to run
```bash
uv pip compile req.in --python-platform x86_64-manylinux_2_28 --python-version 3.13
uv pip compile req.in --python-platform aarch64-manylinux_2_28 --python-version 3.13
uv venv $SCRATCH/lic && uv pip install --python $SCRATCH/lic pdfplumber
uv pip show --python $SCRATCH/lic <pkg>   # License / classifiers; else dist-info LICENSE files
```
Packages "added" = Linux resolve minus packages already in `backend/uv.lock`.

## Risks / Questions
- The venv install is Windows-built; if a Linux-only package appears in the compile output, its license is read from the wheel/PyPI instead (download without installing).
- Missing or ambiguous license metadata: read the LICENSE file; if still unclear, stop (unclear = stop).
