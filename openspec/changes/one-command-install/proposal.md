Issue: #135

Depends on #134 (merged: the image on GHCR). Not blocked on #112 (LiteLLM): the installer writes today's model id format, and the ids live in one file, so #112 updates them in one line.

## Why

A first install is six manual steps across three tools, and the common mistakes (a wrong model name, a model too large for the machine, a forgotten pull, port 5432 taken) all show up later as an app that starts but can't answer.

## What Changes

- **`install.sh`** (macOS, Linux) and **`install.ps1`** (Windows), run with one command after Docker is installed. Each one:
  - checks Docker and Compose;
  - finds a model provider: host Ollama, reachable *from inside a container*; on macOS with no Ollama, stops and links to native Ollama; otherwise starts the bundled Ollama service, on the NVIDIA GPU when one is present;
  - picks models by **GPU and RAM**: a usable GPU (Apple Silicon running natively, or an NVIDIA card) and 16 GB or more → `llama3.1:8b`; anything else → `qwen2.5:1.5b`; embeddings always `nomic-embed-text` (dimension 768). Prints what it detected and why. Flags override the choice;
  - writes `~/.plumbline/.env` on the first run only, owner-readable, with a generated database password;
  - starts the published image with a user compose file (only port 8000 published), pulls the models through a one-shot `models` service, waits for `/health`, prints the URL and opens the browser;
  - on a re-run, upgrades the image and keeps the config and data.
  - `--help` lists every flag; `--dry-run` prints the plan and does nothing.
- **`install-defaults.json`**: thresholds, model ids, embedding dimension and the `.env` template, read by both scripts. When #112 changes the id format, this is the only file the installer needs changed.
- **`compose.install.yml`**: the user compose file. It runs `db` (no host port), `app`, a profile-gated `ollama` (healthcheck `ollama list`), and a one-shot `models` service. `app` waits for `models` to complete.
- **Release**: a separate job in `release.yml`, the only one with `contents: write`, creates a GitHub Release for a `vX.Y.Z` tag with the two scripts, `install-defaults.json`, `compose.install.yml` and a `SHA256SUMS` file attached. The Install page offers "Verify before running" next to the one-line command. The documented URL is `releases/latest/download/…`, and the script fetches the files for its own tag.
- **CI**: a Linux job runs `install.sh` end to end (bundled Ollama, a tiny model) and checks `/health`, the samples index and a completed answer stream. Another job runs both scripts with `--dry-run` on the same inputs and compares the output (`pwsh` is on the Ubuntu runner).
- **Docs**: the README Quickstart becomes the one command, and clone-and-build moves to Development. *Get started › Install* describes the one-command path. *Choosing a model* gets the benchmark results.

## Confirmed Low-Risk

No backend, API, persistence, retrieval or prompt change. The reference machine keeps `llama3.1:8b`; machines without a usable GPU get the model they would have to choose by hand anyway. Answer quality: No.

## Impact

- New: `install.sh`, `install.ps1`, `install-defaults.json`, `compose.install.yml`, `scripts/` test for the dry-run parity
- `.github/workflows/release.yml`, `.github/workflows/ci.yml`
- `README.md`, `docs/get-started/install.md`, `docs/get-started/choosing-a-model.md` (from #154)
- Repo dev `docker-compose.yml`: unchanged

## Open Questions

- The CI tiny-model tag (chosen in task 4.1), and whether the citation check is stable enough to include.
