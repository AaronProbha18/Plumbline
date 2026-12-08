## 1. Confirm the unknowns

- [x] 1.1 Confirm the unknowns by hand and record them in `design.md`; change the design where a check fails. Done: (i) below. (ii) closed by the green CI job `install-host-ollama`.
  - [x] (i) `ollama list` works as a healthcheck in `ollama/ollama`; the host probe runs from a container with `host-gateway`; `releases/latest/download/<file>` 404s with no release. Recorded in `design.md` (Task 1.1 results).
  - [x] (ii) On Linux, host Ollama on its default 127.0.0.1 bind is unreachable from a container, so the installer falls back to `bundled` with its printed note. Checked by the CI job `install-host-ollama`; green on https://github.com/AaronProbha18/Plumbline/actions/runs/48017076864 (linked in `verification.md`). If CI shows the container can reach it, the design and script change.
  - Not boxes here: (iii) Apple Silicon detection is part of 5.3; (iv) `nvidia-smi` detection and the NVIDIA device reservation are listed as unverified in `verification.md` and need a follow-up issue (needs-hardware); (v) `latest/download` ignoring drafts and prereleases is a post-merge check with 4.2 (see `verification.md`).

## 2. Compose and defaults

- [x] 2.1 `install-defaults.json` (GPU and RAM rule, model ids in today's format, embedding dimension 768, `.env` template) and `compose.install.yml` (`db` with no host port; `app` from GHCR; `ollama` under profile `bundled` with an `ollama list` healthcheck and the NVIDIA device when asked; one-shot `models` pulling via `/api/pull`; `app` waits for `models` to complete). Test: `docker compose -f compose.install.yml config` passes for both profiles, and a manual `up` with host Postgres on 5432 starts.

## 3. Scripts

- [x] 3.1 `install.sh`: Docker and Compose checks, provider detection (probe from a container), GPU and RAM detection with printed reasons, flags overriding each, `--help`, `--dry-run`, first-run-only `.env` (mode 600, generated password), pull, `up -d`, wait for `/health`, open the browser; a re-run upgrades. Test: `--dry-run` for the input matrix in design decision 6.
- [x] 3.2 `install.ps1` with the same flags and output, reading the same `install-defaults.json`; `.env` ACL restricted to the owner. Test: `scripts/` parity check that runs both with `--dry-run` across the matrix and diffs the output.

## 4. CI and release

- [x] 4.1 `ci.yml`: the dry-run parity job (bash and `pwsh` on `ubuntu-latest`), and the end-to-end job (bundled Ollama, a tiny model chosen here by exact tag, check `/health`, the samples index and a completed answer stream). It adds the citation check only after five green runs in a row; otherwise it records why in `design.md`. Runs when the install files change. Ticked: `install-parity`, `install-e2e` and `install-host-ollama` are green on https://github.com/AaronProbha18/Plumbline/actions/runs/48017076864 (linked in `verification.md`).
- [x] 4.2 `release.yml`: a **separate job** for `vX.Y.Z` tags, the only one with `contents: write`, creates a GitHub Release with the four files and a `SHA256SUMS` file for them attached. The image job keeps `packages: write` and the workflow default stays `contents: read`. The scripts fetch `compose.install.yml` and `install-defaults.json` for their own tag. Done: the workflow is written and its stamp-and-checksum step ran locally. The release itself is checked after merge on the first tag (v0.1.1), listed under Post-merge checks in `verification.md`.

## 5. Benchmark and docs

- [ ] 5.1 Benchmark on the 16 GB M1 (native Ollama) and the CPU-only 16 GB Windows laptop: time to first token and to a full answer for both chat models. Confirm or change the rule in `install-defaults.json`. Update *Get started › Choosing a model* with the results and the machines covered.
- [x] 5.2 Moved to #173. Option A: the clone-and-run docs stay until the first release exists, because the `releases/latest/download` one-liners 404 until then. The one-liner README and Install page, the six `docs/run/*` pages, the Choosing-a-model link and the upgrade note are all in #173.
- [ ] 5.3 Manual check, recorded in `verification.md`: macOS with and without Ollama, Windows without Ollama, a re-run upgrade keeping documents, and Docker stopped (exits non-zero, changes nothing). Also check that Docker Desktop and the app still start with the icacls-restricted `.env` on Windows, and record the result in `verification.md` at that time. Also check Apple Silicon on the M1: `uname -m` reports `arm64`, host Ollama is counted as a usable GPU, and the native path picks `llama3.1:8b` at 16 GB.
  - Windows laptop, in **Windows PowerShell 5.1** (not pwsh): (1) download `install.ps1` from the branch and run it with `--ollama bundled` (real run, TLS 1.2 branch); (2) `icacls %USERPROFILE%\.plumbline\.env` lists only your account (SID grant); (3) the app reaches healthy, index a sample and ask one question (Docker Desktop reads the locked `.env`); (4) run the installer again: it keeps the config and upgrades; (5) delete one key from `.env` and run it again: it stops, names the key and leaves the file untouched; (6) optionally repeat (1) in pwsh 7.
  - M1: one install with `--ollama host` and native Ollama: Apple Silicon is detected as a GPU and `llama3.1:8b` is chosen.
