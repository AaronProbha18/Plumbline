# Install

By the end of this page Plumbline is running on your machine and has
answered a question about a document, with a citation.

## Before you start

Tested on: Linux (CI runs the installer end to end with the bundled
Ollama). macOS and Windows have not been checked end to end yet.

You need [Docker](https://docs.docker.com/get-docker/) with Docker Compose,
running. That is all, except on a Mac.

!!! tip "On a Mac"

    Install and start [Ollama](https://ollama.com/download) yourself first:
    it must run on the Mac, not in Docker, so it can use the GPU. On Linux
    and Windows the installer uses your Ollama if a container can reach it,
    and otherwise starts one for you.

## 1. Run the installer

=== "macOS and Linux"

    ```bash
    curl -fsSL https://github.com/AaronProbha18/Plumbline/releases/latest/download/install.sh | sh
    ```

=== "Windows"

    In PowerShell:

    ```powershell
    irm https://github.com/AaronProbha18/Plumbline/releases/latest/download/install.ps1 | iex
    ```

<!-- Remove this note once the first release with the install files exists (#135). -->
!!! warning "Not live until the first release"

    These links work only once Plumbline publishes its first GitHub Release
    with the install files. Until then, download the repository and run
    `sh install.sh` (macOS, Linux) or `.\install.ps1` (Windows) from it.

The installer:

1. Checks that Docker and Compose are running.
2. Looks for Ollama. If a container can reach yours it uses that; on a
   Mac with no Ollama it stops and tells you where to get it; otherwise it
   starts its own, on the NVIDIA GPU if there is one.
3. Chooses the chat model from your GPU and memory, and tells you which
   and why. With a usable GPU (an NVIDIA card, or Apple Silicon running
   Ollama natively) and 16 GB of memory or more it picks `llama3.1:8b`;
   otherwise the smaller `qwen2.5:1.5b`. Embeddings are always
   `nomic-embed-text`.
4. Writes your settings to `~/.plumbline/.env` (on Windows,
   `%USERPROFILE%\.plumbline\.env`), readable only by you, with a generated
   database password. It never overwrites that file.
5. Downloads the images and models, starts Plumbline, waits until it is
   ready and opens <http://localhost:8000>.

Only port 8000 is opened on your machine, so a database you already run on
port 5432 does not get in the way.

To see what the installer would do without doing it, add `--dry-run`. To
choose yourself, `--model`, `--gpu`, `--ram-gb` and `--ollama` override what
it detected; `--help` lists every option. Options need the downloaded
script: `sh install.sh --dry-run`, or `.\install.ps1 --dry-run` on Windows.

### Verify before running

The one line above runs a script from the internet. To read and check it
first, download the script and its checksums from the
[latest release](https://github.com/AaronProbha18/Plumbline/releases/latest),
check, then run:

=== "macOS and Linux"

    ```bash
    curl -fsSLO https://github.com/AaronProbha18/Plumbline/releases/latest/download/install.sh
    curl -fsSLO https://github.com/AaronProbha18/Plumbline/releases/latest/download/SHA256SUMS
    sha256sum --ignore-missing -c SHA256SUMS   # on a Mac: shasum -a 256 --ignore-missing -c SHA256SUMS
    sh install.sh
    ```

=== "Windows"

    ```powershell
    $base = "https://github.com/AaronProbha18/Plumbline/releases/latest/download"
    Invoke-WebRequest "$base/install.ps1" -OutFile install.ps1
    Invoke-WebRequest "$base/SHA256SUMS" -OutFile SHA256SUMS
    $hash = (Get-FileHash install.ps1 -Algorithm SHA256).Hash.ToLower()
    Select-String -SimpleMatch "$hash  install.ps1" SHA256SUMS   # prints a line only if it matches
    .\install.ps1
    ```

## 2. Ask a question

1. Open <http://localhost:8000>.
2. Choose **Try the sample documents**, or **Upload documents** to add
   your own PDF or Word files.
3. Ask a question in your own words. With the samples, try "What is the
   general return window?".
4. Open a citation on the answer to see the passage it came from.

If the answer isn't in your documents, Plumbline tells you that instead.
Here is what happens to your question:

![What happens when you ask: Plumbline finds the passages in your documents most like the question; if the best one is not similar enough it says it can't answer; otherwise the chat model writes an answer from those passages only and cites each one; if it did not answer from the passages with citations it says it can't answer, otherwise it shows the answer with its citations.](../assets/diagrams/ask-flow.svg){ .pl-diagram }

If something doesn't work, see [Troubleshooting](../run/troubleshooting.md).

## Upgrade

Run the same command again. It pulls the newest image and keeps your
settings and documents.
