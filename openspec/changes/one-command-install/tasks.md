## 1. Confirm the unknowns

- [ ] 1.1 Confirm by hand and record in `design.md`: `ollama list` works as a healthcheck in `ollama/ollama`; on Linux, host Ollama on 127.0.0.1 is unreachable from a container via `host.docker.internal` with `host-gateway`; `releases/latest/download/<file>` 404s with no release and ignores drafts and prereleases; how `nvidia-smi` and Apple Silicon are detected without extra tools. Change the design where a check fails.

## 2. Compose and defaults

- [x] 2.1 `install-defaults.json` (GPU and RAM rule, model ids in today's format, embedding dimension 768, `.env` template) and `compose.install.yml` (`db` with no host port; `app` from GHCR; `ollama` under profile `bundled` with an `ollama list` healthcheck and the NVIDIA device when asked; one-shot `models` pulling via `/api/pull`; `app` waits for `models` to complete). Test: `docker compose -f compose.install.yml config` passes for both profiles, and a manual `up` with host Postgres on 5432 starts.

## 3. Scripts

- [x] 3.1 `install.sh`: Docker and Compose checks, provider detection (probe from a container), GPU and RAM detection with printed reasons, flags overriding each, `--help`, `--dry-run`, first-run-only `.env` (mode 600, generated password), pull, `up -d`, wait for `/health`, open the browser; a re-run upgrades. Test: `--dry-run` for the input matrix in design decision 6.
- [x] 3.2 `install.ps1` with the same flags and output, reading the same `install-defaults.json`; `.env` ACL restricted to the owner. Test: `scripts/` parity check that runs both with `--dry-run` across the matrix and diffs the output.

## 4. CI and release

- [ ] 4.1 `ci.yml`: the dry-run parity job (bash and `pwsh` on `ubuntu-latest`), and the end-to-end job (bundled Ollama, a tiny model chosen here by exact tag, check `/health`, the samples index and a completed answer stream). It adds the citation check only after five green runs in a row; otherwise it records why in `design.md`. Runs when the install files change. Written and run by hand locally, but unticked: tick once this PR's own CI run passes `install-parity` and `install-e2e`, and link that run in `verification.md`.
- [ ] 4.2 `release.yml`: a **separate job** for `vX.Y.Z` tags, the only one with `contents: write`, creates a GitHub Release with the four files and a `SHA256SUMS` file for them attached. The image job keeps `packages: write` and the workflow default stays `contents: read`. The scripts fetch `compose.install.yml` and `install-defaults.json` for their own tag. Test: on a fork or a test tag, `releases/latest/download/install.sh` serves the attached file and `sha256sum -c SHA256SUMS` passes. UNVERIFIED - the workflow is written and its stamp-and-checksum step ran locally, but the release itself needs a fork or test tag; this box stays unticked until then. Its real test is the first tag after merge (v0.1.1): confirm the Release shows stamped scripts and `SHA256SUMS`, and that `releases/latest/download/install.sh` resolves.

## 5. Benchmark and docs

- [ ] 5.1 Benchmark on the 16 GB M1 (native Ollama) and the CPU-only 16 GB Windows laptop: time to first token and to a full answer for both chat models. Confirm or change the rule in `install-defaults.json`. Update *Get started › Choosing a model* with the results and the machines covered.
- [ ] 5.2 README: the one command is the Quickstart, and clone-and-build moves to Development. Update *Get started › Install* for the one-command path, with a short "Verify before running" option (download the script and `SHA256SUMS`, check, then run); the one line stays the default, using the URL only once the first release with the assets exists. `mkdocs build --strict`, `check_links.py` and typos pass. NOT satisfied by this PR: it moves to a follow-up issue, because the `releases/latest/download` one-liners 404 until the first release with the assets exists. This PR leaves the README and Install page on the clone-and-run steps; the paste-ready text is in that issue.
- [ ] 5.3 Manual check, recorded in `verification.md`: macOS with and without Ollama, Windows without Ollama, a re-run upgrade keeping documents, and Docker stopped (exits non-zero, changes nothing). Also check that Docker Desktop and the app still start with the icacls-restricted `.env` on Windows, and record the result in `verification.md` at that time.
