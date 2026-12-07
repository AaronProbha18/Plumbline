# Verification: pdf-table-rows

Verified at `HEAD` `c21a1c8` on `feat/80-pdf-table-rows`, 2026-12-07 (the code is unchanged since `a9e158a`; later commits are docs and this change's own files). The commands below were run in this session, one after another (backend, frontend, docs), never at the same time. The evidence log after the verdict holds the per-task records (licences, baseline, red/green runs, the M1 run, the (cid:N) fix and the chain to the final code).

## Checks Run

| Command | Result |
| --- | --- |
| `uv sync --locked --extra ollama` (backend/) | ok |
| `uv run ruff check .` (backend/) | All checks passed |
| `uv run ruff format --check .` (backend/) | 143 files already formatted |
| `uv run python -m pytest -q -rs` (backend/, Postgres up) | **625 passed, 1 skipped** in 248 s. Skip: `tests/test_models.py:67`, needs the configured Ollama models (the running Ollama container has a different model) |
| `npm run lint` (frontend/) | exit 0 |
| `npm run build` (frontend/) | built, exit 0 |
| `npm test` (frontend/) | **Not reliably green on this machine.** Runs on 2026-12-04 (while the backend suite ran at the same time): 3 failed / 461 passed, then two reruns alone 464 passed. Runs on 2026-12-07, backend suite finished first: 1 failed / 463 passed (`src/chat/new-chat.dom.test.tsx`, "Test timed out in 5000ms"), then 2 failed / 462 passed (`new-chat.dom.test.tsx` and `src/collections/collections.dom.test.tsx`, both jsdom tests). `new-chat.dom.test.tsx` run alone passes 3 of 3 (9 to 14 s each, mostly import time). Cause looks like the 5 s test timeout against slow jsdom start-up on this machine, not a logic failure. **Not a pass:** recorded as pending CI. `git diff origin/main..HEAD -- frontend datamodel backend/migrations` is empty, so this change cannot affect these tests. |
| `mkdocs build --strict` | exit 0 (only the MkDocs 2 upgrade notice) |
| `openspec validate pdf-table-rows` | valid |
| `openspec validate --all` | 23 passed, 0 failed |
| Drift check (`datamodel/`) | N/A: no `db-change`, no Alembic revision (empty diff above) |
| `sh scripts/smoke.sh` | not run (not required for a connector-internal change; stack not built) |
| `uv run plumbline-eval --connectors pdf` | run on the M1 before 3.3, see Eval Results; not re-run on `HEAD` by design |

## Scenario Coverage

| Spec scenario | Test |
| --- | --- |
| Table rows on one line | `test_table_row_cells_on_one_line` (5 rows; red on pypdf, green on pdfplumber) |
| Pages and key facts: one section per page, locator `p. N` | `test_page_locators` |
| Pages and key facts: every golden key fact on its supporting page (30/30) | `tests/test_golden.py::test_supporting_text_contains_key_fact[pdf]`: reads `golden.yaml` with `load_golden` and extracts text through the real `PdfConnector`. Shown to fail: with q21's `key_fact` temporarily changed to `S, M, XL` it failed with `AssertionError: q21: 'S, M, XL'`; the change was reverted (`git checkout`) and the test passes again. (An earlier draft of this file wrongly called this scenario uncovered; the ad-hoc script was redundant.) |
| Corrupt files | `test_pdf_conformance` (conformance kit, `corrupt/`) |
| Conformance | `test_pdf_conformance` |
| PDF eval (q21 answered with a citation, or its row on one line and the negation recorded) | M1 run (`run1.summary.json`): q21 not answered; the row is on one line; recorded as the negation question. See Eval Results |
| PDF text has no pdfplumber artefacts | `test_corpus_text_has_no_pdf_artefacts` (red with 9 hits, then green) |
| q21 still fails with the row fixed | M1 run plus the extracted `Frame sizes S, M, L` row (and `test_table_row_cells_on_one_line`) |
| DOCX not run | Not a test: no shared code touched (`git diff origin/main..HEAD` touches `pdf.py`, its tests, docs, openspec and the baseline only) |

## Eval Results

One PDF run on the M1 (`evals/baselines/pdf-table-rows/run1.summary.json`, commit `aee7337`, `qwen2.5:7b`, threshold 0.3, top_k 5, judge validation passed, PASS).

| Metric (PDF) | #26 run 1 / run 2 | this run | rule |
| --- | --- | --- | --- |
| q21 | abstains / abstains | abstains, source at rank 1 | outcome rule applies (below) |
| correctness | 0.967 / 0.967 | 0.967 | no drop: met |
| faithfulness | 0.931 / 0.897 | 0.931 | not under 0.880: met |
| abstention | 1.0 / 1.0 | 1.0 | not under 0.966: met |
| hit-rate | 1.0 / 1.0 | 1.0 | met |
| other PDF questions flipping pass/fail | none | none | met (compared against #26's failure table, correctness only) |

The eval-plan pass rule allows the q21 outcome: the `Frame sizes S, M, L` row is on one line in the extracted text, so the parsing fix is correct and the remaining failure is the negation question. The final code (`HEAD`) was not evaluated end to end; the chain `aee7337` to `HEAD` is the 9-line text diff (evidence log, last section). Faithfulness could not be compared question by question (#26's committed files have none): follow-up #150.

## Deviations

- **`pypdf` moved to the dev group, not removed:** the blank-page test fixture still imports it.
- **Regex edge case:** a literal `(cid:N)` in a document is removed (accepted, `design.md`).
- **Eval ran before 3.3:** the evidence chain from `aee7337` to `HEAD` is in the evidence log (the 9-line text diff); the final code was not evaluated end to end.
- **Spec wording:** the q21 requirement and the "five rows" wording were corrected in `c21a1c8` so the spec matches `eval-plan.md` and the tests; nothing remains to record as a mismatch.

## Verdict

**PASS for this change, with one open item.** Every check relevant to the change passed (backend lint, format and 625 tests; docs build; spec validation; every spec scenario has a test or a recorded eval result), and no eval metric breaks the pass rule. Open: the frontend test suite is intermittently red on this machine from 5 s jsdom timeouts, in files this change does not touch; it is recorded as **pending CI**, not as passed.

## Evidence log (per task)

## 1.1 Licenses

Dependency set from `uv pip compile pdfplumber --python-version 3.13` for `x86_64-manylinux_2_28` and `aarch64-manylinux_2_28` (the Docker image platforms). Both resolve to the same 8 packages. Metadata and license files were read from the Linux wheels for both platforms (`pip download --only-binary`), not from a Windows install. `charset-normalizer` is already in `backend/uv.lock`; the other 7 are new.

Stop rule: GPL, AGPL, non-open-source or unclear. Allowed: permissive, and LGPL as a normal library.

| Package | Version | License (from wheel metadata) | New | Verdict |
| --- | --- | --- | --- | --- |
| pdfplumber | 0.11.11 | MIT (classifier + `LICENSE.txt`) | yes | OK |
| pdfminer.six | 20260107 | MIT | yes | OK |
| pypdfium2 | 5.15.2 | BSD-3-Clause, Apache-2.0, bundled third-party licenses (see below) | yes | OK |
| pillow | 13.0.0 | MIT-CMU; bundled libs (see below) | yes | OK |
| cryptography | 51.0.1 | Apache-2.0 OR BSD-3-Clause | yes | OK |
| cffi | 2.1.1 | MIT-0 | yes | OK |
| pycparser | 3.12 | BSD-3-Clause | yes | OK |
| charset-normalizer | 3.5.3 | MIT | no (in lock) | OK |

### pypdfium2 bundled binary

The Linux wheels (both architectures) ship one native library, `pypdfium2_raw/libpdfium.so`. The wheel carries `LICENSES/` (Apache-2.0, BSD-3-Clause, CC-BY-4.0) and `BUILD_LICENSES/` for what is built in:

- `pdfium-binaries.txt`: MIT (Benoit Blanchon's build). `pdfium.txt`: BSD-3-Clause (PDFium authors).
- Other bundled components are permissive (abseil, freetype, harfbuzz, icu, lcms, libjpeg-turbo, openjpeg, libpng, libtiff, zlib, simdutf, and so on).
- A search of `BUILD_LICENSES/` for GPL/LGPL/MPL/non-commercial terms found two files. `icu.txt` quotes GPL text only for autoconf build scripts, under the "special exception" for files distributed with an Autoconf-generated configure script; these are not linked code. `cibw_musl/libgcc_and_libstdc++.txt` is the GCC runtime exception and applies to musl builds only; the `manylinux` wheels are glibc.
- The `android/`, `cibw_musl/`, `pbin_musl/` and `v8_xfa/` subfolders cover other build variants. The PDFium variant of `libpdfium.so` does not change the verdict: PDFium is BSD-3-Clause, and V8, which only XFA builds add, is BSD-3-Clause too. The wheel has no V8/XFA module.

### pillow bundled libraries

Both wheels vendor shared libs in `pillow.libs/` (libavif, brotli, freetype, harfbuzz, libjpeg, lcms2, liblzma, openjp2, png16, sharpyuv, tiff, webp, xcb, Xau, zstd). Pillow's `LICENSE` documents them: freetype is dual FTL/GPLv2 (FTL applies; GPL is the alternative, not a requirement); liblzma is public domain (its GPL parts are scripts and build files, "none of these files end up in the binaries"). libXau and libxcb are covered by the X Consortium / MIT text in Pillow's `LICENSE`.

The Pillow SBOM lists `libimagequant` (GPL-3.0-or-later) and `FriBiDi` (LGPL-2.1-or-later) as **optional**. Neither is in `pillow.libs/` or `PIL/` in the wheel, so they are not shipped. Using them would need a source build.

### cryptography

Rust crate `self_cell` is `Apache-2.0 OR GPL-2.0-only`: choose Apache-2.0. The wheel bundles OpenSSL 4.1.1 and states no licence for it. Confirmed from source: `LICENSE.txt` at tag `openssl-4.1.1` (commit 084cfcafe95b030d95397788996ddcd5a2130e80, github.com/openssl/openssl) is the Apache License 2.0. `cryptography` is a new transitive dependency, pulled in by pdfminer.six.

### Verdict

**PASS.** No GPL, AGPL, non-open-source or unclear licence in the shipped Linux set (x86-64 and ARM64), and no LGPL is linked.

## 2.1 Baseline and premise check (no pre-run)

Decision: no new pre-run. The baseline is #26's two committed PDF runs, `evals/baselines/answer-generation-format/agf-run1.summary.json` and `agf-run2.summary.json` (commit `ff824fc`, Apple M1 arm64, judge `ollama:qwen2.5:7b`, threshold 0.3, top-k 5). Answering code is unchanged since: #130 and #131 touched serialisation and types only. Evals run on the M1 with `qwen2.5:7b`, for the post run too.

| Metric (PDF) | run 1 | run 2 |
| --- | --- | --- |
| correctness | 0.967 | 0.967 |
| faithfulness | 0.931 | 0.897 |
| abstention | 1.0 | 1.0 |
| hit-rate | 1.0 | 1.0 |

Failing PDF question, from #26's failure table (`archive/2026-12-04-answer-generation-format/eval-plan.md`): **pdf q21** only, "abstained, source retrieved", in both runs.

**q21** ("Does the Trail E-Bike come in an XL frame size?", key fact "S, M, L", `trail-ebike-manual` p. 1). Its source is a row of the Specifications table (`Frame sizes | S, M, L`, `evals/corpus-src/trail-ebike-manual.md:14`). The current pypdf output on page 1 (read in this task) puts every cell of that table on its own line (`Frame sizes`, then `S, M, L`, with the other rows likewise), so the row is flattened. Premise check: **q21 is a table question, so the change has a real target.** That the flattening causes the abstention is plausible, not proven: the question is also a negation ("XL?") and the passage was retrieved.

Consequence: the measurable effect is one question, 0.033, which is inside the run-to-run noise on faithfulness (0.931 vs 0.897). A correctness-threshold pass rule cannot work. The golden set has no other question that depends on table rows, so it cannot show more.

## 3.1 / 3.2 Table-row test, red then green

The five-row test `test_table_row_cells_on_one_line` was run on the **unchanged pypdf connector** before 3.2's change, and failed on every row:

```
FAILED tests/test_pdf_connector.py::test_table_row_cells_on_one_line[trail-ebike-manual-p. 1-cells0]
FAILED tests/test_pdf_connector.py::test_table_row_cells_on_one_line[trail-ebike-manual-p. 1-cells1]
FAILED tests/test_pdf_connector.py::test_table_row_cells_on_one_line[trail-ebike-manual-p. 2-cells2]
FAILED tests/test_pdf_connector.py::test_table_row_cells_on_one_line[trail-ebike-manual-p. 2-cells3]
FAILED tests/test_pdf_connector.py::test_table_row_cells_on_one_line[meeting-notes-2026-q3-p. 2-cells4]
5 failed, 4 passed in 0.77s
```

After 3.2 (pdfplumber), `uv run pytest tests/test_pdf_connector.py`: 9 passed (conformance kit, corrupt files raise `ParseError`, page locators and title, no-text PDF, entry point, five table rows). Golden key facts on their supporting pages: 30/30 (ad-hoc script over `evals/connectors/pdf/golden.yaml`, first supporting page per question). Golden key-fact check output (ad-hoc script, first supporting page per answerable question, case-insensitive, newlines folded): `30 / 30`, no `MISS` lines.

Full suite, clean setup (`uv sync --locked --extra ollama`, Postgres up via `docker compose up -d db`), `uv run python -m pytest -q -rs` in `backend/`: **624 passed, 1 skipped** (the skip is `tests/test_models.py:67`, needs a running Ollama). `ruff check` and `ruff format --check` clean.

The first run of the suite was a setup problem (Postgres down, `ollama` extra missing) and is not a result. The clean run found one real break: `tests/test_error_map.py::test_parse_error_422` asserted pypdf's exception text in the log. It now asserts what #119 requires instead of any library's wording: the log record carries `exc_info` and its `__cause__` is an exception from the PDF library (`pdfplumber` or `pdfminer`; `parse()` raises `from exc`, so the test fails loudly if that changes). The `ParseError` and its 422 body are unchanged.

`pypdf` moved from runtime to the dev group, not removed: `tests/test_pdf_connector.py` still imports `PdfWriter` to build the blank-page fixture. Its locked version stays 7.1.0. New locked packages: pdfplumber 0.11.11, pdfminer-six, pypdfium2, pillow, cryptography, cffi, pycparser (the set licence-checked in 1.1).

## 4.1 Evidence run (M1)

One PDF run on the M1, `qwen2.5:7b` judge, `llama3.1:8b` answering, `nomic-embed-text` embeddings, threshold 0.3, top_k 5, golden version `0fe95e6a5d59`, started 2026-12-04T13:11:25Z. Judge agreement: correctness 1.0, faithfulness 0.9. Result PASS. Latency p50 38 966 ms, p95 67 921 ms. The summary is `evals/baselines/pdf-table-rows/run1.summary.json`: host macOS arm64 (Apple M1, 8 CPUs, Python 3.13.14), duration 2 163 s, exit code 0, judge validation passed, branch head commit `aee7337`. The full report is not committed.

| Metric (PDF) | #26 run 1 | #26 run 2 | this run |
| --- | --- | --- | --- |
| correctness | 0.967 | 0.967 | 0.967 |
| faithfulness | 0.931 | 0.897 | 0.931 |
| abstention | 1.0 | 1.0 | 1.0 |
| hit-rate | 1.0 | 1.0 | 1.0 |

- **No pass/fail flip against #26**: all 29 answerable questions other than q21 are correct, as in #26's runs, and all 10 unanswerable questions abstain.
- **q21** still abstains ("I can't answer that from the indexed documents."), with the source retrieved at rank 1 (`support_score` 0.655, the same figure as in #26). The `trail-ebike-manual` p. 1 chunk in the run's citations (q18 to q20) reads `Frame sizes S, M, L` on one line, so the parsing fix is correct and the remaining failure is the negation question. This is the outcome `eval-plan.md` allows. Second-run trigger (a) does not apply: the failure is the predicted, explained outcome.
- **Faithfulness** was not compared question by question: #26's committed files have no per-question faithfulness. This run has q04 and q10 unfaithful (27 of 29 faithful, 0.931). Gap noted; see the follow-up issue draft.
- **`(cid:127)` found in this run's citation text** (returns-policy p. 2, trail-ebike-manual p. 2): see task 3.3. The eval ran on the code before that fix.

## 3.3 Strip of pdfplumber's (cid:N) tokens

Test `test_corpus_text_has_no_pdf_artefacts` (every corpus PDF except `corrupt/`: no `(cid:` token, no control character) run **before** the fix:

```
E   AssertionError: 9 artefacts: [('meeting-notes-2026-q3.pdf', 'p. 3'), ('returns-policy.pdf', 'p. 2'), ('trail-ebike-manual.pdf', 'p. 2')]
1 failed, 9 passed
```

Fix: the `_CONTROL` regex in `pdf.py` also matches `(cid:N)` and one following space, so the bullet leaves no leading space. After it: `tests/test_pdf_connector.py` 10 passed.

**Before/after corpus text diff** (all sections of all 4 corpus PDFs extracted with `pdf.py` before and after the fix, then `diff`):

```
60c60
< (cid:127) If the battery supplier misses the new date, the launch slips into October and misses the
---
> If the battery supplier misses the new date, the launch slips into October and misses the
62c62
< (cid:127) The harbour district store depends on planning approval for the shop sign, expected in
---
> The harbour district store depends on planning approval for the shop sign, expected in
81,84c81,84
< (cid:127) Gift cards
< (cid:127) Fuel canisters and other hazardous goods
< (cid:127) Personalised or engraved items
< (cid:127) Items marked "Final Sale" at checkout
---
> Gift cards
> Fuel canisters and other hazardous goods
> Personalised or engraved items
> Items marked "Final Sale" at checkout
120,122c120,122
< (cid:127) Charge the battery at temperatures between 10 and 30 degrees Celsius.
< (cid:127) Do not leave the battery on the charger for more than 24 hours.
< (cid:127) For storage longer than one month, keep the battery at around 60 percent charge.
---
> Charge the battery at temperatures between 10 and 30 degrees Celsius.
> Do not leave the battery on the charger for more than 24 hours.
> For storage longer than one month, keep the battery at around 60 percent charge.
```

9 lines changed (9 removed, 9 added), and a script confirmed that each changed line is exactly the old line without its `(cid:127) ` prefix; no other line differs (same line count, 136 lines). This is the bound on the risk: the final code was not evaluated end to end, and its text differs from the evaluated code only by these 9 prefixes. The next full baseline evaluates it as a side effect.

Golden key facts on the fixed text: `30 / 30` (no MISS lines).

Full backend suite (Postgres up, `uv sync --locked --extra ollama`, `uv run python -m pytest -q -rs`): **625 passed, 1 skipped**; the skip is `tests/test_models.py:67` (needs the configured Ollama models; the running Ollama container only had a different model). `ruff check` and `ruff format --check` clean.

## Why the final code is not re-evaluated: the chain

1. **The eval ran on commit `aee7337`** (`git_commit` in `run1.summary.json`; M1, `qwen2.5:7b`, threshold 0.3, top_k 5). That commit already has the pdfplumber connector (task 3.2).
2. **The final code is `HEAD`** (`a9e158a`, task 3.3 on top of it).
3. **The only code difference between them is task 3.3**: `git diff --stat aee7337..HEAD -- backend evals docs` shows two files, `backend/src/plumbline/connectors/builtin/pdf.py` (the regex also removes `(cid:N)` and one following space) and `backend/tests/test_pdf_connector.py` (the corpus-wide artefact test). Nothing under `evals/` (golden set, corpus, baselines other than this change's) and no dependency or lock file differs. The commits in between (`b34cab9`, `f8add76`) only touch `openspec/`.
4. **The only text difference that regex makes on the corpus** is the 9-line diff in section 3.3: each changed line is the old line without its `(cid:127) ` prefix, checked by script. The golden key facts are 30/30 on the fixed text.

So the evaluated text and the final text differ only by those 9 bullet prefixes. That bounds the risk; the next full baseline evaluates the final code as a side effect.
