"""unanswered_questions resolution state

Revision ID: 0005
Revises: 0004
"""

from alembic import op

revision = "0005"
down_revision = "0004"


def upgrade() -> None:
    op.execute(
        """
        ALTER TABLE unanswered_questions
          ADD COLUMN resolved_at timestamptz,
          ADD COLUMN resolved_document_id bigint
            REFERENCES documents(id) ON DELETE SET NULL,
          ADD COLUMN resolved_document_title text,
          ADD COLUMN last_rechecked_at timestamptz
        """
    )


def downgrade() -> None:
    op.execute(
        """
        ALTER TABLE unanswered_questions
          DROP COLUMN resolved_at,
          DROP COLUMN resolved_document_id,
          DROP COLUMN resolved_document_title,
          DROP COLUMN last_rechecked_at
        """
    )
