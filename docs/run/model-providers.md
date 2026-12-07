# Model providers

Plumbline uses two language models: a chat model that writes answers, and
an embedding model that lets it search your documents. You choose each with
a `provider:model` setting, for example `ollama:llama3.1:8b`. See
[Configuration](configuration.md) for `PLUMBLINE_LLM` and
`PLUMBLINE_EMBEDDINGS`.

## Ollama (included)

Ollama is the only provider included today. It runs the models on your own
machine.

- Install Ollama and download the models, as in
  [Install](../get-started/install.md).
- When Plumbline runs in Docker and Ollama runs on your machine, set
  `PLUMBLINE_MODEL_BASE_URL` to `http://host.docker.internal:11434`, which
  is how the container reaches your machine. The `.env.example` file
  already has this.
- On a Mac, run Ollama itself rather than inside Docker, so it can use the
  GPU.

## Other providers

No other provider is included in the image yet. To use one, Plumbline has
to be built with that provider's LangChain package:

1. Add the provider's package as an extra in `backend/pyproject.toml`, next
   to the existing `ollama` one, and update the lock file with `uv lock`
   (the image installs from the lock file).
2. Build with the extra's name:

   ```bash
   PLUMBLINE_TAG=local-<extra> docker compose build --build-arg PROVIDER=<extra>
   ```

   The `PLUMBLINE_TAG` name keeps your build apart from the published
   image, so a later `docker compose pull` can't replace it. Add the same
   line, `PLUMBLINE_TAG=local-<extra>`, to your `.env` so `docker compose
   up` uses your build.

3. Set `PLUMBLINE_LLM` and `PLUMBLINE_EMBEDDINGS` to that provider's
   `provider:model` names, then start Plumbline.

With a hosted provider, the passages of your documents that Plumbline uses
to answer a question are sent to that provider. With Ollama on your own
machine they stay there.

If you change the embedding model, read the note on the vector size in
[Configuration](configuration.md) first.
