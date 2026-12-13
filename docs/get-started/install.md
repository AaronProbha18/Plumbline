# Install

By the end of this page Plumbline is running on your machine and has
answered a question about a document, with a citation.

## Before you start

Tested on: 16 GB Apple M1, Ollama running natively.

You need:

- [Docker](https://docs.docker.com/get-docker/) with Docker Compose.
- [Ollama](https://ollama.com), installed and running. It runs the language
  models on your own machine, so your documents stay there.
  It is the only supported model provider; any other provider stops Plumbline
  at startup.
- Git, to download Plumbline's settings and start file.

!!! tip "On a Mac"

    Run Ollama itself, not inside Docker: it can then use the GPU.

## 1. Download Plumbline

This downloads the start file and the example settings. The Plumbline
program itself arrives in step 4 as a ready-made image.

```bash
git clone https://github.com/AaronProbha18/Plumbline.git
cd Plumbline
```

## 2. Download the models

```bash
ollama pull llama3.1:8b
ollama pull nomic-embed-text
```

The first answers questions; the second turns your documents into
something Plumbline can search. These are the models Plumbline is set up
for. Check the Ollama library for current names if a pull fails.

## 3. Create your settings file

=== "macOS"

    ```bash
    cp .env.example .env
    ```

=== "Windows"

    ```powershell
    Copy-Item .env.example .env
    ```

    In Command Prompt, use `copy .env.example .env`.

=== "Linux"

    ```bash
    cp .env.example .env
    ```

The file already names the two models above and tells Plumbline how to
reach Ollama, so you don't need to edit it. Every setting is described in
[Configuration](../run/configuration.md).

## 4. Start Plumbline

```bash
docker compose up
```

The first start downloads the Plumbline image
(`ghcr.io/aaronprobha18/plumbline`) and sets up its database. Leave this
terminal open; Plumbline runs until you stop it with ++ctrl+c++.

## 5. Ask a question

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

## What changes later

These steps are today's. A planned one-command install will replace steps
1 to 4. This page will be updated when it arrives.
