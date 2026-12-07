# Choosing a model

Plumbline writes its answers with a chat model that runs on your own
machine through Ollama. The model you pick decides how fast answers come
and how good they are. This page says what has been tried.

## What has been tested

| Machine | Chat model | Used for |
| --- | --- | --- |
| Apple M1 with 16 GB of memory, Ollama running natively | `llama3.1:8b` | The [Install](install.md) steps |
| Windows laptop, CPU only (no graphics card used) | `qwen2.5:1.5b` | Development |

That is the whole list. Plumbline has not been measured on other machines
or other models, and this page gives no memory guidance beyond these two
rows. A wider benchmark is not available yet; this page will be updated
when it is.

## What to expect

- A bigger model usually answers better and needs more memory. A smaller
  one, like `qwen2.5:1.5b`, runs on a laptop without a graphics card.
- Plumbline's quality results describe the models they were measured with.
  If you use a different chat model, the [quality page](../use/quality.md)
  marks its result as not current.

## Switch to another model

1. Download it: `ollama pull qwen2.5:1.5b` (use the name from the Ollama
   library).
2. In your `.env` file, set `PLUMBLINE_LLM` to `ollama:` followed by that
   name, for example `PLUMBLINE_LLM=ollama:qwen2.5:1.5b`.
3. Restart Plumbline.

Every model setting is described in
[Configuration](../run/configuration.md), and other providers in
[Model providers](../run/model-providers.md). If the model isn't found,
see [Troubleshooting](../run/troubleshooting.md).
