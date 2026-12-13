## Context

The answer graph puts `id` (`c1`…), `document_id`, `title`, `filename`, `locator` and `text` on each citation, and the chat stream sends all but `filename`. `record_answer` (`features/feedback/service.py`) copies only `document_id`, `title`, `filename` and `locator` into `answers.citations` (`jsonb`, migration 0002). On restore, `conversations.service.get` maps those to `TurnCitation` and adds `indexed`. `Citations.tsx` expands a citation only when `text` is set, and labels the expandable card `[{c.id}]`. Document delete is one autocommit `DELETE`; chunks cascade. Saved citations key documents by public id (`doc_…`), the same id the delete route takes. Spike and decisions: #211.

## Decisions

### Store `id` and `text` with each saved citation

- **Choice**: add `id` and `text` to the keys `record_answer` copies.
- **Alternatives**: store `text` only (the restored card would render `[undefined]`, and the bracket markers in the answer text would not match a card); re-fetch from the index by chunk id (no chunk id is stored, and chunks vanish on delete or re-ingest; rejected in #211).
- **Why**: a restored citation then has the same shape as a live one, so the frontend needs no new branch.
- **ADR**: none (local to this change).

### Old answers stay as they are

- **Choice**: `id` and `text` are optional on `TurnCitation`; for answers saved before this change restore returns `id` and `text` as `null` and renders title and locator as today. `null`, not an absent key: the service builds each citation with explicit `.get` in the schema's field order, because the response bytes follow the model's field order and a variable key set would change them.
- **Alternatives**: backfill from the index (the chunk is not identifiable, and may be gone).
- **Why**: nothing to recover reliably; the existing branch already renders this case.
- **ADR**: none.

### Clear text on document delete, in one transaction

- **Choice**: `documents.service.delete` runs, inside `conn.transaction()`, an `UPDATE answers` that removes the `text` key from every citation whose `document_id` matches, then the existing `DELETE`. Title, locator and `id` stay. Restore then reports `indexed: false`, so the card shows title, locator and "Source no longer indexed".
- **Alternatives**: a nightly sweep (text outlives the delete); a "Source deleted" label (needs the API to tell deleted from unindexed, and the user acts the same either way; dropped in #218).
- **Why**: deleting a document must remove its contents everywhere (#211, #192). One transaction means no window where the document is gone but its text is not.
- **ADR**: none.

## Interfaces

```python
class TurnCitation(BaseModel):
    id: str | None = None        # "c1"…; null on answers saved before this change
    document_id: str
    title: str
    locator: str
    text: str | None = None      # null before this change, or after the document was deleted
    indexed: bool
```

```sql
-- documents.repo: clear one document's passages from saved answers (verified by the repo test on Postgres)
UPDATE answers
SET citations = (
  SELECT jsonb_agg(CASE WHEN e->>'document_id' = %(doc)s THEN e - 'text' ELSE e END ORDER BY n)
  FROM jsonb_array_elements(citations) WITH ORDINALITY AS t(e, n)
)
WHERE citations @> jsonb_build_array(jsonb_build_object('document_id', %(doc)s::text));
```

The frontend `Citation` type already has optional `id`, `text` and `indexed`; only its comment changes.

## Data

No migration. `answers.citations` elements gain `id` and `text` keys for new answers; the data-model description of the column is updated. Size per answer: at most about 5 KB before TOAST compression (#211).

## Risks / Open Questions

- The `UPDATE` scans `answers` with a `jsonb @>` filter and no index. Fine at single-user scale; add a GIN index only if delete gets slow.
- Verified on Postgres by the repo test: `ORDER BY n` keeps citation order and `e - 'text'` drops only that key. The first draft failed with `AmbiguousParameter` (Postgres could not type `%(doc)s` inside `jsonb_build_object`), fixed with `::text`.
