"""models/plumbline: valid, and the generated tables keep the shape recorded in the plan.
That it equals Alembic head is the drift gate's job (tools/drift.py), not a test here."""

import ddl
import validate
from model import load, model_dir

COLUMNS = {
    "documents": [
        "id",
        "public_id",
        "content_hash",
        "title",
        "filename",
        "connector",
        "embedding_model",
        "created_at",
    ],
    "chunks": ["id", "document_id", "ordinal", "text", "locator", "embedding"],
    "answers": [
        "id",
        "public_id",
        "question",
        "answer",
        "abstained",
        "citations",
        "chat_model",
        "embedding_model",
        "abstain_threshold",
        "conversation_id",
        "scope",
        "created_at",
    ],
    "conversations": ["id", "public_id", "title", "scope", "created_at", "updated_at"],
    "feedback": ["id", "answer_id", "rating", "reason", "comment", "updated_at"],
    "unanswered_questions": [
        "id",
        "public_id",
        "key",
        "dismissed_at",
        "dismissal_reason",
        "dismissal_note",
        "resolved_at",
        "resolved_document_id",
        "resolved_document_title",
        "last_rechecked_at",
        "created_at",
        "updated_at",
    ],
    "collections": ["id", "public_id", "name", "created_at", "updated_at"],
    "document_collections": ["id", "document_id", "collection_id"],
    "jobs": [
        "id",
        "public_id",
        "kind",
        "state",
        "done",
        "total",
        "payload",
        "result",
        "error",
        "runner_id",
        "started_at",
        "finished_at",
        "created_at",
        "updated_at",
    ],
    "starter_questions": ["id", "document_id", "chunk_id", "question", "created_at"],
    "starter_question_runs": [
        "id",
        "document_id",
        "processed_at",
        "generated",
        "kept",
        "failed_attempts",
    ],
}


def test_plumbline_model(monkeypatch):
    monkeypatch.setenv("PLUMBLINE_EMBEDDING_DIM", "8")
    m = load(model_dir("models/plumbline"))
    assert validate.validate(m) == []
    tables = ddl.build_objects(m)["tables"]
    assert {n: list(t["columns"]) for n, t in tables.items()} == COLUMNS
    assert tables["documents"]["columns"]["id"]["def"] == "id bigserial NOT NULL"
    assert (
        tables["chunks"]["columns"]["embedding"]["def"]
        == "embedding vector(8) NOT NULL"
    )
