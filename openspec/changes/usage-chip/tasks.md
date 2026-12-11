Starts after #204 (#112) merges: merge `main` in once, then begin.

## 1. Graph

- [ ] 1.1 After merging `main` with #112 in it, capture the request fixture on that graph before editing it (design D2). Not on today's graph: #112 changes the graph, so an earlier capture would pin the wrong baseline. Fixture: a recording fake model, four cases (answered, retried then answered, retried then abstained, not in sources); commit the fixture and the byte-identity test, passing on the unchanged graph.
- [ ] 1.2 `generate` records `calls` (D1: tokens from `.usage` or null, `ms`, `sources`, `reason`). Tests: the byte-identity test still passes; two entries on retry with the right reasons; missing usage -> null tokens.

## 2. Service and storage

- [ ] 2.1 Alembic revision `answers.usage jsonb` nullable (D4) and `datamodel/models/plumbline/domains/rag/tables/answers.yaml` in the same task. Tests: upgrade and downgrade; plumbline-drift passes.
- [ ] 2.2 Chat service adds `model` (D1); the recorder stores `usage`; `done` carries it, `[]` on refusal before generation (D5); no cost field (D3). If #200 landed first, merge its `done` fields. Tests: done payload has exactly the call fields and no text; `[]` on threshold refusal; stored row matches.
- [ ] 2.3 Conversation restore returns `usage` per turn, null for older rows. Tests: two-call answer restored identically; a pre-change row -> null.

## 3. Frontend

- [ ] 3.1 Adapter and restore read `usage` from `done` and from turns; types. Tests: wire-format and restore cases (list, `[]`, null).
- [ ] 3.2 `UsageChip` and its panel (D6): totals, call count, per-call rows, hidden nulls, "no model call", no chip for null, "local, no cost". Unit tests per state.
- [ ] 3.3 Expand preference in browser storage (the `shell/collapsed.ts` pattern) and accessibility. DOM tests: Enter and Space toggle `aria-expanded`, the panel region is announced, the choice carries to a new answer, unavailable storage -> collapsed.

## 4. Docs

- [ ] 4.1 User docs chat page (the chip, "local, no cost", "no model call") and the backend guide's stream contract (`done.usage`). `mkdocs build --strict`, `check_links.py`.
