"""jobs

Revision ID: 0008
Revises: 0007
"""

from alembic import op

revision = "0008"
down_revision = "0007"


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE jobs (
          id          bigserial PRIMARY KEY,
          public_id   text UNIQUE NOT NULL,
          kind        text NOT NULL CHECK (kind IN ('recheck_all')),
          state       text NOT NULL DEFAULT 'queued'
            CHECK (state IN ('queued', 'running', 'succeeded', 'failed')),
          done        int NOT NULL DEFAULT 0,
          total       int NOT NULL DEFAULT 0,
          payload     jsonb NOT NULL,
          result      jsonb,
          error       text,
          runner_id   text,
          started_at  timestamptz,
          finished_at timestamptz,
          created_at  timestamptz NOT NULL DEFAULT now(),
          updated_at  timestamptz NOT NULL DEFAULT now()
        )
        """
    )
    op.execute(
        "CREATE UNIQUE INDEX jobs_one_active_per_kind ON jobs (kind)"
        " WHERE state IN ('queued', 'running')"
    )


def downgrade() -> None:
    op.execute("DROP TABLE jobs")
