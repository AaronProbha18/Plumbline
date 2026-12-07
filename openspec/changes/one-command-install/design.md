## Context

Users today clone the repo, copy `.env.example`, pull models by hand and build from source. #134 publishes `ghcr.io/aaronprobha18/plumbline`. Tag `v0.1.0` exists but no GitHub Release does.

## Decisions

1. **A script, not `docker compose -f oci://…` alone.** OCI compose can't detect a GPU, pick models or generate a password, and needs Compose 2.34+.
2. **Model choice: GPU and RAM.** RAM alone sends the 16 GB CPU-only Windows laptop to `llama3.1:8b`, which is too slow there. Rule: usable GPU and ≥16 GB → `llama3.1:8b`, else `qwen2.5:1.5b`. "Usable GPU" means Apple Silicon with native Ollama, or `nvidia-smi` succeeds (Linux/Windows). The thresholds live in `install-defaults.json`; the benchmark (task 5.1) confirms them on the two reference machines.
3. **Host Ollama is probed from a container.** On Linux, host Ollama listens on 127.0.0.1 by default, so a host-side check can pass while the app can't connect. The script runs a throwaway container that calls `http://host.docker.internal:11434/api/tags` with `host-gateway`. If that fails on Linux/Windows, it uses the bundled service and prints one line explaining why. On macOS it stops with a fix (`OLLAMA_HOST`).
4. **Start order.** `ollama` (profile `bundled`, healthcheck `ollama list`) → `models` (`depends_on: service_healthy`; pulls via the provider's `/api/pull`) → `app` (`depends_on: models: service_completed_successfully`, `db: service_healthy`). For host Ollama, `models` points at `host.docker.internal`.
5. **Model ids in today's format** (`ollama:llama3.1:8b`). #112 must already handle hand-written `.env` files with the old form, so the installer adds no new problem. Its ids sit only in `install-defaults.json`.
6. **One defaults file for two scripts.** Both read `install-defaults.json`; a CI job compares the two `--dry-run` outputs for a matrix of inputs (GPU yes/no, RAM 8/16/32, host Ollama yes/no, OS). Detection is overridable by flags so the matrix needs no real hardware.
7. **Versioned delivery.** The release attaches the four files. `releases/latest/download/` excludes drafts and prereleases and returns 404 until a release exists, so the docs publish the URL only after the first real release with the assets. **Unverified:** that 404 behaviour; task 1.1 confirms it.
8. **Least privilege and checksums.** Creating a release needs `contents: write`; only the release job gets it, and the image job keeps `packages: write`. The release attaches `SHA256SUMS` so careful users can download, check, then run.
9. **Config is written once.** A re-run never touches `~/.plumbline/.env`; it runs `docker compose pull` and `up -d`. The image migrates on start.

## Risks / Trade-offs

- macOS and Windows are checked by hand only; Linux is end-to-end in CI.
- Piping a script into a shell: the script is short, published in the repo, and offers `--dry-run`.

## Task 1.1 results

Checked 2026-12-07 on Docker Desktop (Windows), Docker Engine 29.10.1, Compose 5.8.1.

| Unknown | Result |
| --- | --- |
| `ollama list` as a healthcheck in `ollama/ollama` | **Confirmed.** A container with `--health-cmd "ollama list"` reached `healthy` in about 6 s, and `OLLAMA_HOST` is `0.0.0.0:11434` inside the image. The image has no `curl` or `wget`, so the `models` service uses `curlimages/curl` (36 MB) and not the Ollama image (design decision 4 otherwise unchanged). |
| `releases/latest/download/<file>` returns 404 with no release | **Confirmed** for this repo today (no release exists): `HTTP/1.1 404 Not Found` for `.../releases/latest/download/install.sh`. |
| `latest/download` ignores drafts and prereleases | **UNVERIFIED** - needs a fork with a draft and a prerelease and no full release; task 4.2's test covers it. Until then the docs publish the URL only after the first full release. |
| Linux host Ollama on 127.0.0.1 is unreachable from a container via `host.docker.internal` + `host-gateway` | **UNVERIFIED** - needs a Linux host (not Docker Desktop) running Ollama with its default bind. The script probes from a container, so it is correct either way; only the explanatory line depends on it. |
| `nvidia-smi` and Apple Silicon detection | **UNVERIFIED on real hardware.** Chosen: NVIDIA when `nvidia-smi -L` exits 0 (Linux, Windows; no extra tool); Apple Silicon when `uname -m` is `arm64` on macOS (Windows has no Apple case). Needs a machine with each. |
| `compose.install.yml` shape | `docker compose config` passes with no profile, `bundled` and `bundled-nvidia`. NVIDIA device reservation in the bundled service needs the NVIDIA container toolkit on the host: **UNVERIFIED** (no NVIDIA host here). |
| `/api/pull` body `{"model": ...}` | **UNVERIFIED** against the Ollama docs of the version users run (older releases used `name`); task 4.1's end-to-end job exercises it. |

Changes to the decisions above: the bundled service is split into `ollama` (profile `bundled`) and `ollama-nvidia` (profile `bundled-nvidia`, alias `ollama`), because Compose cannot add a device reservation conditionally. On a re-run the provider and models come from the existing `.env` (decision 9: config is written once), so a re-run never re-probes.

## Task 4.1 results

- **CI tiny model:** `qwen2.5:0.5b` (exact tag, passed as `--model ollama:qwen2.5:0.5b`). A local run of `install.sh` with it on Docker Desktop pulled both models through `/api/pull` with the `{"model": ...}` body (the row above is confirmed for the `ollama/ollama:latest` pulled on 2026-12-07), indexed the four samples and ended the chat stream with `done`, with host Postgres already on 5432.
- **Citation check: not included.** One local run produced a `citations` event, but a 0.5b model's behaviour is not shown stable by one run. The job checks only that the stream ends in `done` with no `error` event. Add the citation check after five green CI runs in a row.
- **What it tests:** `install-e2e` tests the installer against the published image, not this PR's app code.
- **Gating:** the two install jobs run only when an install file or `ci.yml` changes (an `install-changes` job reads `git diff`), so they are not in the `main` ruleset's required checks. Add them there only if they should block merges.
- **UNVERIFIED:** the first CI run of both jobs. Nothing here ran on GitHub Actions; `pwsh` being preinstalled on `ubuntu-latest` is from the design, not checked.

## Host Ollama probe (follow-up to 1.1)

Both scripts probe **from inside a container** (a throwaway `curlimages/curl` with `--add-host host.docker.internal:host-gateway`, calling `/api/tags`). If that fails and Ollama answers on the host's own `localhost:11434`, Linux and Windows fall back to `bundled` and print `Ollama: bundled (host Ollama is not reachable from a container (it listens on 127.0.0.1 only))`; macOS stops with the `OLLAMA_HOST=0.0.0.0` message.

Tested 2026-12-07 on Docker Desktop for Windows, with a listener on `127.0.0.1:11434` only:

- **Not reproducible here:** the container *reached* the 127.0.0.1-only listener (Docker Desktop proxies to the Windows host), so `host` was chosen. This machine cannot show the native-Linux connection refused.
- **Reproduced:** the fallback branch, by making the container probe fail (a `docker` stub that fails `docker run`) while the listener stayed up. `install.sh` printed the line above for Linux and the `OLLAMA_HOST` stop message for macOS (exit 1). With no listener: `bundled (no Ollama found on this machine)`, and macOS stops with the install-Ollama message.
- `install.ps1`: the host-reachable case printed the same result as `install.sh`; its fallback branch was not exercised (the stub did not apply to `docker.exe`).
- **Still UNVERIFIED:** the Linux-native refusal itself (needs a Linux host with Ollama on its default bind). The code does not depend on it, because it decides from the container probe.

## Task 1.1 (ii): the CI check for the Linux loopback bind

The CI job `install-host-ollama` is the 1.1 (ii) check. On `ubuntu-latest` it installs Ollama with Ollama's official script (not pinned; `OLLAMA_VERSION` can pin it later), leaves the default bind, asserts the listener is loopback-only, then runs `sh install.sh --dry-run` and requires the exact line `Ollama: bundled (host Ollama is not reachable from a container (it listens on 127.0.0.1 only))`.

- It uses auto-detect on purpose: `--ollama host` or `--ollama bundled` is a forced override that skips the probe, so it would not exercise it. `--dry-run` still runs the container probe and changes nothing.
- It has not run on GitHub. It also assumes the runner has no Ollama service of its own beforehand (the job logs `command -v ollama`) and that the official install script works there with or without systemd (it falls back to `ollama serve`). Both are UNVERIFIED.
- If the job shows the container CAN reach a loopback-only Ollama, the assumption in decision 3 is wrong and the design and script must change: the line would then read `Ollama: host (reachable from a container)`.
