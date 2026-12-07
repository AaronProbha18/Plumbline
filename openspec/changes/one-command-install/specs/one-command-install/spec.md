## ADDED Requirements

### Requirement: One-command install
After Docker is installed, one command per OS SHALL install and start Plumbline from the published image, without a clone or a build.

#### Scenario: Mac with Ollama
- **GIVEN** a Mac with Docker Desktop and Ollama running, and nothing else
- **WHEN** the person runs the one-line command
- **THEN** Plumbline is answering at `http://localhost:8000` with no other step, using host Ollama

#### Scenario: Mac without Ollama
- **GIVEN** a Mac with Docker but no Ollama
- **WHEN** the command runs
- **THEN** it stops before starting anything, explains in one sentence why native Ollama is needed, and links to the Ollama download

#### Scenario: Linux or Windows without Ollama
- **GIVEN** a Linux or Windows machine with Docker and no Ollama reachable from a container
- **WHEN** the command runs
- **THEN** the bundled Ollama service starts, the chosen models are pulled with visible progress, and the app answers

#### Scenario: Host Ollama unreachable from a container
- **GIVEN** Linux with Ollama running on the host but listening only on 127.0.0.1
- **WHEN** the command runs
- **THEN** it uses the bundled Ollama service and prints one line saying why

#### Scenario: Docker missing
- **GIVEN** Docker not installed or not running
- **WHEN** the command runs
- **THEN** it exits non-zero with one plain sentence and the Docker install link, and changes nothing

#### Scenario: Postgres already on 5432
- **GIVEN** Postgres already listening on host port 5432
- **WHEN** the command runs
- **THEN** the install succeeds

### Requirement: Model choice by GPU and RAM
The installer SHALL choose `llama3.1:8b` only when a GPU Ollama can use (Apple Silicon running natively, or an NVIDIA card) is present and the machine has 16 GB of RAM or more, and `qwen2.5:1.5b` otherwise; embeddings SHALL always be `nomic-embed-text`. It SHALL print what it detected and why it chose, and flags SHALL override the choice.

#### Scenario: CPU-only 16 GB machine
- **GIVEN** a machine with 16 GB of RAM and no usable GPU
- **WHEN** the command runs
- **THEN** it picks `qwen2.5:1.5b` and prints the detected RAM, that no usable GPU was found, and the model chosen

#### Scenario: Small machine
- **GIVEN** a machine with less than 16 GB of RAM
- **WHEN** the command runs
- **THEN** it picks the small chat model and prints which model and why

#### Scenario: GPU machine
- **GIVEN** an NVIDIA GPU or Apple Silicon with native Ollama, and 16 GB or more
- **WHEN** the command runs
- **THEN** it picks `llama3.1:8b`

### Requirement: Config and upgrade
The installer SHALL write `~/.plumbline/.env` (Windows: `%USERPROFILE%\.plumbline\.env`) only on the first run, and a re-run SHALL upgrade the image while keeping config and data.

#### Scenario: Re-run upgrades
- **GIVEN** an existing install
- **WHEN** the command runs again
- **THEN** the image is upgraded, `.env` is unchanged, and indexed documents are still there

#### Scenario: Generated config
- **GIVEN** the generated `.env`
- **WHEN** read
- **THEN** the database password is not the default `plumbline`, and the file is readable only by its owner

### Requirement: A readable, safe script
The scripts SHALL be published in the repo and attached to each release, and SHALL keep the same behaviour on every OS.

#### Scenario: Help and dry run
- **GIVEN** the script
- **WHEN** anyone reads it
- **THEN** `--help` lists every flag, `--dry-run` prints what it would do without doing it, and it never asks for or stores a secret beyond the generated database password

#### Scenario: Scripts in step
- **GIVEN** `install.sh` and `install.ps1`
- **WHEN** either changes
- **THEN** for the same inputs both pick the same models and write the same config, checked in CI by comparing `--dry-run` output

#### Scenario: Release assets
- **GIVEN** a `vX.Y.Z` tag
- **WHEN** the release workflow runs
- **THEN** a GitHub Release exists with `install.sh`, `install.ps1`, `install-defaults.json`, `compose.install.yml` and a `SHA256SUMS` file covering them attached, and `releases/latest/download/install.sh` serves that version

#### Scenario: Least privilege in the release workflow
- **GIVEN** `release.yml`
- **WHEN** read
- **THEN** only the job that creates the GitHub Release has `contents: write`, the image job has `packages: write` and no `contents: write`, and the workflow default stays `contents: read`

#### Scenario: Verify before running
- **GIVEN** the *Install* page
- **WHEN** a person wants to check the script first
- **THEN** it shows how to download the script and `SHA256SUMS`, check the checksum, and then run it, while the one-line command stays the default

#### Scenario: CI end to end
- **GIVEN** CI
- **WHEN** the install script changes
- **THEN** a job runs it end to end on Linux with the bundled Ollama and a tiny model, and checks `/health`, that the samples index, and a completed answer

### Requirement: Docs match the install
The README and docs site SHALL describe the one-command install.

#### Scenario: README
- **GIVEN** the README
- **WHEN** read
- **THEN** the Quickstart is the one-command path, clone-and-build is under Development, and `mkdocs build --strict` passes

#### Scenario: Install and Choosing a model pages
- **GIVEN** *Get started › Install* and *Get started › Choosing a model*
- **WHEN** this lands
- **THEN** Install describes the one-command install, and Choosing a model gives the GPU and RAM guidance from the benchmark and lists the machines it covered
