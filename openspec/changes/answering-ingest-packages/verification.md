# Verification: answering-ingest-packages

Partial: rag-verify extends this file once every task is done.

## Baselines

- Database: container `plumbline-99-parity-db` (`pgvector/pgvector:pg18`), host port 5433, volume `plumbline-99-parity-pgdata`; migrated to head; the eight sample documents under `evals/connectors/{pdf,docx}/corpus` indexed (41 chunks); one collection ("Sample PDFs") holding the four PDFs, so scoped and unscoped runs differ.
- Embedding model: `ollama:nomic-embed-text` (768 dims), Ollama container `plumbline-99-parity-ollama` on host port 11435 (`PLUMBLINE_MODEL_BASE_URL`), digest `0a109f422b47e3a30ba2b10eca18548e944e8a23073ee3f3e947efcf3c45e59f`.
- Pre-move dump: `.parity/main.jsonl` (gitignored), taken at commit 5c6db97 with no production changes; 800 rows. A second dump on the same tree compared identical, so query embeddings are repeatable.
- `--compare` checked by hand: self-compare exit 0, 1e-5 nudge exit 1, 1e-7 nudge exit 0, altered digest refused (exit 1).
- Commit 4dbb8ca (task 2.1) had only a partial test run (link, boundary and graph tests, after the one failing link test was fixed). Task 2.2's full backend run (794 passed, 1 skipped) passed on top of it.

## Retrieval parity (task 3.1)

Branch dump with `PgVectorRetriever`, same db, documents and model digest as the baseline, then compared with the pre-move dump, from `backend/`:

```text
$ uv run python ../scripts/retrieval_parity.py --out ../.parity/branch.jsonl
wrote ..\.parity\branch.jsonl
$ uv run python ../scripts/retrieval_parity.py --compare ../.parity/main.jsonl ../.parity/branch.jsonl
identical: 800 rows
exit 0
```

Chunk ids and ranks match exactly and every score is within 1e-6, for every eval question, unscoped and with the one collection scope.
