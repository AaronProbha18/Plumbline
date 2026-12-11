Starts after #204 (#112) merges: merge `main` in once, then begin. Task 3.1 also needs #206's local Langfuse stack.

## 1. Foundations

- [ ] 1.1 Dependency review, no code: the exact OpenTelemetry SDK and OTLP/HTTP exporter packages (no gRPC), versions, licences, what each pulls in (protobuf or not), and #112's cooldown rule. **Stop for the owner's approval** before adding anything.
- [ ] 1.2 `core/` tracing protocol, `NoopTracer` and `MemoryTracer` (design D1); boundary rules and an evidence case: `opentelemetry` only in `infra/tracing.py`, `infra/tracing.py` only at composition roots, `answering/` and features import neither.
- [ ] 1.3 Settings (D2, D3): the four variables, validation, secret `repr=False`; `configuration.md` rows (the settings-docs test). Tests: off by default; incomplete or invalid configuration fails naming the variable, no value echoed.

## 2. Chat-answer tracing

- [ ] 2.1 `infra/tracing.py` (D4): OTLP/HTTP exporter, batch processor with a bounded queue, drop when full, first failure logged once; auth headers built; lazy import so `off` imports no OpenTelemetry. Tests: no OpenTelemetry import when off; a failing exporter leaves answers unaffected and logs once.
- [ ] 2.2 Adapter spans in `infra/models.py` (D5): `generate`, `generate-retry`, `embed` with the parameters on the wire, tokens, cost, latency, error class and sanitised message; dimension, never the vector. Wire-identity test (D6).
- [ ] 2.3 Graph spans `retrieve` and `decide`, and the chat root span at the composition root. Test with `MemoryTracer`: one trace, the five spans and their attributes; the OpenAPI fixture and `test_response_bytes.py` unchanged.
- [ ] 2.4 Content filtering (D2): `metadata` drops content attributes, `full` keeps them. Tests for both levels.
- [ ] 2.5 Key-leak scan: fake keys in the environment; spans, log lines and exported attributes contain no key, secret or `Authorization` value.

## 3. Langfuse check

- [ ] 3.1 Against a local Langfuse: one test export with the synthetic samples at `full`; settle the endpoint form, the ingestion-version header and the `usage_details` / `cost_details` keys; replace D5's UNVERIFIED notes and adjust attributes. Moved here from #206: with #206's `tracing` profile up and `PLUMBLINE_TRACE=full`, one chat answer shows as one trace with the expected spans in Langfuse (manual check; screenshot in the PR, synthetic sample documents only).

## 4. Docs

- [ ] 4.1 Backend guide (spans, levels, the pinned `gen_ai.*` version), `privacy.md` tracing row (what each level holds; `full` exports question and passage text; hosted Langfuse is a third party; delete-everything can't reach exported data). `mkdocs build --strict`, `check_links.py`. Remove the "Export arrives with #205" box from `docs/run/tracing.md` (#206), and check its settings table against the settings as built.
