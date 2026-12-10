"""Add the re_embed job kind

Revision ID: 0012
Revises: 0011
"""

from alembic import op

revision = "0012"
down_revision = "0011"


def upgrade() -> None:
    op.execute(
        "ALTER TABLE jobs DROP CONSTRAINT jobs_kind_check,"
        " ADD CONSTRAINT jobs_kind_check"
        " CHECK (kind IN ('recheck_all', 'starter_questions', 're_embed'))"
    )


def downgrade() -> None:
    op.execute(
        """
        DO $$
        BEGIN
          IF EXISTS (SELECT 1 FROM jobs WHERE kind = 're_embed') THEN
            RAISE EXCEPTION 'delete re_embed jobs first';
          END IF;
        END $$
        """
    )
    op.execute(
        "ALTER TABLE jobs DROP CONSTRAINT jobs_kind_check,"
        " ADD CONSTRAINT jobs_kind_check"
        " CHECK (kind IN ('recheck_all', 'starter_questions'))"
    )
