## Context

After #112, `infra/models.py` holds the adapter: one function per call kind, the exact messages and parameters sent (including Ollama's `num_ctx`), `.usage` and latency. `answering/graph.py` retrieves, decides on the threshold, and generates with one corrective retry. ADR 0005 (as amended) keeps `answering/` and features free of `infra` imports; the boundary tests enforce it. #119 sanitises error messages.

## Decisions

### D1. Protocol in core, OpenTelemetry in infra

```python
class Tracer(Protocol):
    def span(self, name: str, attributes: Mapping[str, object] | None = None) -> ContextManager["Span"]: ...

class Span(Protocol):
    def set(self, key: str, value: object, *, content: bool = False) -> None: ...
    def error(self, exc: BaseException) -> None: ...
```

`NoopTracer` (default) and `MemoryTracer` (tests) live in `core/`. `infra/tracing.py` implements it with OpenTelemetry and is the only `opentelemetry` importer, imported only at composition roots, and lazily, so with tracing off nothing imports OpenTelemetry. `build_graph` and the adapter take a `Tracer`.

### D2. Levels and content filtering in one place

`content=True` marks message text, outputs, retrieved text and the question. The tracer drops those at `metadata` and keeps them at `full`. Callers never branch on the level. `off` gives the no-op tracer. Values are exactly `off`, `metadata`, `full`; there is no `on` alias, so `full` is never implied.

### D3. Settings validation

Not `off` and the endpoint or either key missing, or a value outside the three: startup fails naming the variable, never echoing a value. The secret key is `repr=False`.

### D4. Export

OTLP over HTTP (no gRPC) with protobuf or JSON as task 1.1 decides; a batch span processor with a bounded queue; a full queue drops spans. The first export failure is logged once (no secrets), later ones are counted, not logged. Plumbline builds `Authorization: Basic base64(public:secret)` and `x-langfuse-ingestion-version: 4` itself.

### D5. Spans

Root `chat` per turn (`langfuse.trace.name`), then `embed` (model id, dimension, tokens, latency; never the vector), `retrieve` (query as content, `top_k`, scope, chunk public ids and scores), `decide` (threshold, best score, outcome), `generate` / `generate-retry` (model id, provider, `api_base`, the parameters actually sent, messages and output as content, finish reason, tokens, cost, latency, error class and sanitised message). Attribute keys follow the issue's table; the `gen_ai.*` convention version is one constant.

UNVERIFIED (settled in task 3.1 against a local Langfuse): the endpoint form (`/api/public/otel` or `/v1/traces`), whether the pinned server accepts the ingestion-version header, and the keys inside `usage_details` and `cost_details`.

### D6. Wire identity

A capture of the request bodies the adapter sends with the no-op tracer and with the OpenTelemetry tracer, for the same inputs; byte-identical.

### D7. Overlaps

- #116 (per-call usage in `generate`) and #114 (`top_k` required in `build_graph`) change the same code; whichever lands later adapts.
- #142 may remove the retry; if it lands first, there is no `generate-retry` span.
- #203 updates `privacy.md` for hosted models; this change adds the tracing row.

## Interfaces

See D1. Settings:

```python
trace: Literal["off", "metadata", "full"] = "off"
trace_endpoint: str | None
langfuse_public_key: str | None
langfuse_secret_key: str | None = field(repr=False)
```

## Data

None in Plumbline.

## Risks / Open Questions

- Task 3.1 needs a local Langfuse; see the proposal's dependency note.
- Dependency choice is gated on task 1.1's approval.
