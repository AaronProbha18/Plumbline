# Choosing a model

Plumbline writes its answers with a chat model that runs on your own
machine through Ollama. The model you pick decides how fast answers come
and how good they are. This page says what has been tried.

## What has been tried

| Machine | Chat model | Used for |
| --- | --- | --- |
| Apple M1 with 16 GB of memory, Ollama running natively | `llama3.1:8b` | The [Install](install.md) steps |
| Windows laptop with 16 GB of memory and an Intel i5 processor, CPU only (no graphics card used) | `qwen2.5:1.5b` | The one-command install. See the timings below. |
| Same Windows laptop | `llama3.1:8b` | Timed once. See the timings below. |

### Timings on the Windows laptop

Intel Core i5-1335U, 15.6 GB of memory, Windows 11, Docker Desktop with an
8 GB memory limit, bundled Ollama, no graphics card used. Each time is one
request for one question over the four sample documents, from sending the
question to the end of the answer. Plumbline sends the answer after it is
complete, so the first word and the last word arrive together. These are
single runs, not averages.

| Chat model | First answer after install | Next answers |
| --- | --- | --- |
| `qwen2.5:1.5b` | about 63 seconds | 4 to 6 seconds |
| `llama3.1:8b` | about 585 seconds (10 minutes) | about 243 seconds (4 minutes) |

Pulling `llama3.1:8b` took about 9 minutes on this connection. While answering, Ollama used 5.8 GB of the 7.6 GB it could see.

This is why the installer picks `llama3.1:8b` only on a machine with a
usable graphics card (or an Apple Silicon Mac running Ollama natively) and
16 GB or more, and `qwen2.5:1.5b` on any other machine.

The M1 has not been timed yet. Plumbline has not been measured on other
machines or other models, and this page gives no memory guidance beyond
these rows.

## What to expect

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
