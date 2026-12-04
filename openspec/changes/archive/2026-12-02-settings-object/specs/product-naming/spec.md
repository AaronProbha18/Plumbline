## REMOVED Requirements

### Requirement: Legacy env vars stop startup

**Reason**: `PLUMBLINE_` is the only environment prefix (#91). `core/settings.py` no longer scans for `INSIGHT_RAG_*`.
**Migration**: Rename any `INSIGHT_RAG_*` variable to its `PLUMBLINE_*` name; a leftover old variable is ignored.

## MODIFIED Requirements

### Requirement: Old names only where allowed

Outside the legacy connector-group warning, its test, this spec, and
`openspec/changes/**`, the repository SHALL contain no `insight-rag`,
`insight_rag` or `INSIGHT_RAG`.

#### Scenario: Repository search

- **GIVEN** the repository
- **WHEN** searched for `insight-rag`, `insight_rag` or `INSIGHT_RAG`
- **THEN** matches appear only in the legacy connector-group warning, its test, this spec and `openspec/changes/**`
