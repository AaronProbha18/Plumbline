# Install

By the end of this page Plumbline is running on your machine and has
answered a question about a document, with a citation.

## Before you start

You need:

- [Docker](https://docs.docker.com/get-docker/) with Docker Compose.
- [Ollama](https://ollama.com), installed and running. It runs the language
  models on your own machine, so your documents stay there. On a Mac, run
  Ollama itself, not inside Docker: it can then use the GPU.
- Git, to download Plumbline.

## 1. Download Plumbline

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

```bash
cp .env.example .env
```

The file already names the two models above and tells Plumbline how to
reach Ollama, so you don't need to edit it. Every setting is described in
[Configuration](../run/configuration.md).

## 4. Start Plumbline

```bash
docker compose up --build
```

The first start builds Plumbline and sets up its database. Leave this
terminal open; Plumbline runs until you stop it with Ctrl+C.

## 5. Ask a question

1. Open <http://localhost:8000>.
2. Choose **Try the sample documents**, or **Upload documents** to add
   your own PDF or Word files.
3. Ask a question in your own words. With the samples, try "What is the
   general return window?".
4. Open a citation on the answer to see the passage it came from.

If the answer isn't in your documents, Plumbline tells you that instead.

If something doesn't work, see [Troubleshooting](../run/troubleshooting.md).

## What changes later

These steps are today's. Two planned changes will shorten them:

- Plumbline will be published as a ready-made image, so step 1 (download)
  and the build in step 4 go away.
- A one-command install will replace steps 1 to 4.

This page will be updated when either arrives.
