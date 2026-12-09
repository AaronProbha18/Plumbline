"""Index starter_questions.chunk_id and unanswered_questions.resolved_document_id

Plain CREATE INDEX, not CONCURRENTLY: CONCURRENTLY cannot run inside Alembic's
transaction, and both tables are small on a single-user install.

Revision ID: 0010
Revises: 0009
"""

from alembic import op

revision = "0010"
down_revision = "0009"


def upgrade() -> None:
    op.execute("CREATE INDEX starter_questions_chunk ON starter_questions (chunk_id)")
    op.execute(
        "CREATE INDEX unanswered_questions_resolved_document"
        " ON unanswered_questions (resolved_document_id)"
    )


def downgrade() -> None:
    op.execute("DROP INDEX unanswered_questions_resolved_document")
    op.execute("DROP INDEX starter_questions_chunk")
