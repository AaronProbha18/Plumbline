Issue: #205

Depends on #112 (PR #204): model spans are created in its adapter in `infra/models.py`. The span-attribute check needs a local Langfuse (task 3.1). Implementation starts after #204 merges; `main` is merged in once then.

## Why

Plumbline keeps no record of what went into and out of the model for an answer, so a bad answer can't be explained after the fact and the routing and quality work has nothing to measure from. The maintainer decided: export OpenTelemetry spans to Langfuse; Plumbline stores no traces itself.

## What Changes

This change covers the chat answer. Job and eval root spans are a follow-up issue.

- A tracing protocol in `core/` (start a span, set attributes, record an error), a no-op default and an in-memory fake for tests. `infra/tracing.py` is the only module that imports `opentelemetry`, wired at the composition roots.
- Settings: `PLUMBLINE_TRACE` (`off` default, `metadata`, `full`), `PLUMBLINE_TRACE_ENDPOINT`, `PLUMBLINE_LANGFUSE_PUBLIC_KEY`, `PLUMBLINE_LANGFUSE_SECRET_KEY`. Tracing is off unless configured; `metadata` is the recommended level; `full` is only ever set explicitly, and the docs say it exports question and passage text.
- Chat-answer trace: a root span per turn, `embed`, `retrieve`, `decide`, `generate` and `generate-retry` spans, with the attributes in the issue's table (`gen_ai.*` at a pinned convention version plus the `langfuse.observation.*` mapping).
- `metadata` drops message text, outputs, retrieved text and the question; `full` keeps them.
- Never exported: keys and secrets, embedding vectors, raw tracebacks (the error class and #119's sanitised message only). A test scans spans, logs and attributes for fake keys.
- Export over OTLP/HTTP through a batch processor with a bounded queue: when full, spans are dropped; an export failure never fails or slows an answer and is logged once.
- The request on the wire is identical with tracing on and off (a test).
- Docs: the backend guide, `configuration.md` rows, and a privacy row for tracing in `privacy.md` (what each level holds, hosted Langfuse is a third party, delete-everything can't reach exported data).

## Non-Goals

- Job and eval root spans (`job:<kind>`, per document and per question): follow-up issue.
- Plumbline storing, listing or viewing traces.
- LiteLLM callbacks.
- Starting Langfuse (#206 has the optional local stack).
- Deleting exported data; cost budgets; the usage display (#116, #113).
- The generic `OTEL_EXPORTER_OTLP_*` variables.

## Capabilities

### New

- `tracing`: chat-answer traces exported to Langfuse over OTLP/HTTP.

### Modified

- none

## Risk

| Area | Yes/No | Note |
| --- | --- | --- |
| Answer quality (retrieval, ranking, chunking, embeddings, prompts, graph) | No | Spans observe calls; a test asserts the wire request is identical with tracing on and off. |
| Connector / ingestion | No | |
| Auth / document ACLs | No | |
| Public API or stream contract | No | No response model changes (OpenAPI fixture and `test_response_bytes.py`). New settings only. |
| Persistence / migration | No | |
| New external dependency or service | Yes | OpenTelemetry SDK and OTLP/HTTP exporter (task 1.1 review); traces go to a Langfuse the operator configures. |

## Impact

`core/` (tracing protocol), `infra/tracing.py`, `infra/models.py`, `answering/graph.py`, `core/settings.py`, `api/app.py`, `api/deps.py`, `features/chat`; `backend/pyproject.toml` and `uv.lock` after approval; tests including boundaries; `docs/guides/backend-development-guide.md`, `docs/run/configuration.md`, `docs/run/privacy.md`. Overlaps: #116 and #114 also change `build_graph` and `generate`, and #142 may remove the retry span.
