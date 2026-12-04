"""unanswered_questions

Revision ID: 0004
Revises: 0003
"""

import secrets
import time

from alembic import op

revision = "0004"
down_revision = "0003"

_CROCKFORD = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"


def _public_id(prefix: str) -> str:
    # Copy of ingestion.new_public_id: migrations must not import app code.
    value = (time.time_ns() // 1_000_000) << 80 | secrets.randbits(80)
    ulid = "".join(_CROCKFORD[(value >> shift) & 31] for shift in range(125, -1, -5))
    return f"{prefix}_{ulid}"


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE unanswered_questions (
          id               bigserial PRIMARY KEY,
          public_id        text UNIQUE NOT NULL,
          key              text UNIQUE NOT NULL,
          dismissed_at     timestamptz,
          dismissal_reason text CHECK (dismissal_reason IN
            ('fixed', 'not_a_problem', 'other')),
          dismissal_note   text CHECK (char_length(dismissal_note) <= 500),
          created_at       timestamptz NOT NULL DEFAULT now(),
          updated_at       timestamptz NOT NULL DEFAULT now()
        )
        """
    )
    conn = op.get_bind()
    # The key expression is a copy of unanswered._KEY.
    keys = conn.exec_driver_sql(
        r"""
        SELECT DISTINCT lower(regexp_replace(btrim(a.question), '\s+', ' ', 'g'))
        FROM answers a LEFT JOIN feedback f ON f.answer_id = a.id
        WHERE a.abstained OR f.rating = 'down'
        """
    ).fetchall()
    for (key,) in keys:
        conn.exec_driver_sql(
            "INSERT INTO unanswered_questions (public_id, key) VALUES (%s, %s)",
            (_public_id("uq"), key),
        )


def downgrade() -> None:
    op.execute("DROP TABLE unanswered_questions")
