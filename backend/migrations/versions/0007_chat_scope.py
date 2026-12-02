"""answers.scope and conversations.scope

Revision ID: 0007
Revises: 0006
"""

from alembic import op

revision = "0007"
down_revision = "0006"


def upgrade() -> None:
    op.execute("ALTER TABLE answers ADD COLUMN scope jsonb")
    op.execute("ALTER TABLE conversations ADD COLUMN scope jsonb")


def downgrade() -> None:
    op.execute("ALTER TABLE conversations DROP COLUMN scope")
    op.execute("ALTER TABLE answers DROP COLUMN scope")
