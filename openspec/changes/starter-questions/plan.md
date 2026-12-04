## Task
2.2 The retrieval check and one-document processing in `service.py` with SQL in `repo.py`. Slow work first, outside any transaction: choose passages, call the model, parse, run the retrieval checks. Then one short transaction writes the kept questions and the run row. A failure before that write stores nothing and leaves the document unprocessed. Test: the model call happens with no open transaction (the scripted model asserts `conn.info.transaction_status` is idle). Tests with a scripted model and fake embeddings: kept only when top score clears the threshold and the source chunk is retrieved; zero kept still writes the run row; the document, its chunks and embeddings unchanged (row counts and an embedding compared before and after).

## Scope
- Guides read: backend development guide (sections 1, 6, 7, 8), `design.md` "The retrieval check" and "The sweep and its race", ADR 0005.
- `repo.py`: `next_unprocessed` (newest first, with the remaining count), `chunk_count`, `chunks_at`, `lock_document`, `insert_question`, `insert_run`.
- `service.process_document(conn, document_pk, llm, retriever, threshold) -> (generated, kept)`: pick positions, load those chunks, one model call, `parse_questions`, retrieval check per question (kept when top score >= threshold and the source chunk is among the top 5), then one `conn.transaction()` that locks the document row (`FOR SHARE`), inserts kept questions and the run row. If the document was deleted meanwhile it writes nothing. `generated` = questions that survived parsing.
- Retriever and model are injected (`retriever(question, top_k)`, `llm.invoke(prompt).content`), as `unanswered` does, so `service.py` imports no flat module.

## Not in scope
- The sweep loop and the job handler (2.3), submitting (3.1), the endpoint (3.2).

## Files
| File | Change |
| --- | --- |
| `backend/src/plumbline/features/starter_questions/repo.py` | new |
| `backend/src/plumbline/features/starter_questions/service.py` | add `PROMPT`, `process_document` |
| `backend/tests/test_starter_questions_process.py` | new, db tests |

## Tests
- Model call and retrieval run with `transaction_status` idle (spec: "Per document, no long transaction").
- Kept only when the top score clears the threshold and the source chunk is in the top 5; each of the two failures drops the question.
- Zero kept still writes the run row (`generated` n, `kept` 0); a model that returns nothing usable too.
- Documents, chunks, an embedding unchanged before and after.
- Model error: nothing stored, document still returned by `next_unprocessed`.
- Document deleted during the model call: no error, no rows.
- Prompt numbers passages `[1]..[k]` and asks for up to 3 questions with a tag.

## Checks to run
- `cd backend && uv run ruff check . && uv run ruff format --check . && uv run python -m pytest -q -rs`
- `uvx pre-commit run --files <changed files>`

## Risks / Questions
- None blocking. `chunks_at` positions are 0-based positions in `ordinal` order, not ordinal values (ordinals are 0..n-1 from ingest today; positions stay right if that ever changes).
