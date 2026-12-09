<!-- DRAFT skeleton. rag-verify completes it; nothing below is a recorded result. -->

## Checks Run

| Command | Result |
| --- | --- |
| | |

CI run for this PR (tasks 4.1 and 1.1 (ii)): https://github.com/AaronProbha18/Plumbline/actions/runs/48017076864 at `e23943a`. Green: `install-changes`, `install-parity` (with shellcheck), `install-e2e`, `install-host-ollama`. `install-e2e` runs the real installer end to end, so it is also the end-to-end test of the narrowed `models` service.

## Manual check 5.3 and benchmark 5.1: Windows laptop

Machine: Core i5-1335U, 15.6 GB, Intel Iris Xe only (no usable GPU), Windows 11, Docker Desktop (engine 29.10.1, 8 GB limit), host Postgres already on 5432. Windows PowerShell 5.1, `install.ps1` from the branch at `e23943a`, `--ollama bundled`. Deviation: the app was published on port 18000 (patched copies of `install.ps1` and `compose.install.yml` in a temp folder; repo files untouched), because 8000 was taken on this machine.

| Step | Result |
| --- | --- |
| Download path | With `PLUMBLINE_BASE_URL` set to the branch's raw URL, the lone script fetched its files over HTTPS (5.1, TLS) and `--dry-run` printed the plan and changed nothing. Without it, the script fails with a clear 404 on `releases/latest` (no release yet). |
| 1. Real run | Exit 0 in 162 s (some images already cached). Chose `qwen2.5:1.5b` ("no usable GPU found"). |
| 2. `icacls .env` | Only `EXAFLUENCE-INC\<user>:(R,W)`: the SID grant works. |
| 3. Healthy, index, answer | `/health` ok; `POST /documents/samples` indexed 4, failed 0; chat stream `citations`, 23 `delta`, `done`, no `error`. Docker Desktop read the locked `.env`. |
| 4. Re-run | Exit 0 in 29 s; `.env` byte-identical; the 4 sample documents were kept (`created: false`). |
| 5. Missing key | Deleted `PLUMBLINE_EMBEDDING_DIM`: exit 1, message names the key and the file, "Nothing was changed."; file byte-identical; containers still up. |
| Docker not running | Simulated with `DOCKER_HOST=tcp://127.0.0.1:1` (Docker Desktop was not stopped, to leave other containers alone): exit 1, "Docker is not installed or not running. Install and start it: https://docs.docker.com/get-docker/", and `~/.plumbline` was not created. |
| 6. pwsh 7 | Not run (optional). |

Timings (5.1), one run each, question "What is the general return window?":

| Chat model | First request after install/switch | Warm |
| --- | --- | --- |
| `qwen2.5:1.5b` | 63 s | 5.9 s and 3.8 s |
| `llama3.1:8b` | 585 s | 243 s |

`llama3.1:8b` pull: 543 s; Ollama container memory 5.8 GiB of 7.6 GiB. The stream delivers all events at the end of generation, so time to first token equals time to full answer. The rule in `install-defaults.json` (CPU-only goes to `qwen2.5:1.5b`) is confirmed for this machine; no change.

Cleaned up afterwards: `plumbline-app` containers, volumes and network removed, `~/.plumbline` deleted.

Not covered here: the M1 (Apple Silicon detection and `--ollama host`), macOS with and without Ollama.

## Scenario Coverage

| Spec scenario | Test |
| --- | --- |
| | |

## Eval Results

N/A per eval-plan (no retrieval, prompt, ranking, chunking, model-default or judge change).

## Post-merge checks

Run after merge, on the first tag (v0.1.1). Not part of this PR's verdict.

- [ ] The v0.1.1 Release shows `install.sh` and `install.ps1` with the tag stamped in, plus `install-defaults.json`, `compose.install.yml` and `SHA256SUMS`.
- [ ] `sha256sum -c SHA256SUMS` passes on the downloaded files.
- [ ] `https://github.com/AaronProbha18/Plumbline/releases/latest/download/install.sh` resolves to the attached file.
- [ ] `latest/download` ignores drafts and prereleases (needs a fork test, or accept as documented GitHub behaviour once observed).
- [ ] Add `install-changes` and `install-parity` as required checks on the `main` ruleset (`.github/rulesets/main.json`, then `sh scripts/apply_rulesets.sh`) right after merge.
- [ ] Confirm Dependabot picks up `compose.install.yml`.

## Unverified (needs hardware)

- `nvidia-smi -L` GPU detection on a real NVIDIA host (Linux and Windows).
- The NVIDIA device reservation in the `ollama-nvidia` service (needs the NVIDIA container toolkit on the host).

Apple Silicon detection and the manual macOS and Windows checks are task 5.3.

## Deviations

User docs for the installer follow in #173, after the first release (option A: the releases/latest one-liners 404 until a release exists). REVIEW.md 'Every diff' user-docs item is deliberately deferred.

## Verdict

PENDING
