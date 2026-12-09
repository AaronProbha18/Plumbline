"""Record which embedding model made a document's vectors

NULL means unknown: existing rows stay NULL. The app fills them on start from
its configured model; this migration reads no app configuration.

Revision ID: 0011
Revises: 0010
"""

from alembic import op

revision = "0011"
down_revision = "0010"


def upgrade() -> None:
    op.execute("ALTER TABLE documents ADD COLUMN embedding_model text")


def downgrade() -> None:
    op.execute("ALTER TABLE documents DROP COLUMN embedding_model")
