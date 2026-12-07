"""starter_questions, starter_question_runs and the starter_questions job kind

Revision ID: 0009
Revises: 0008
"""

from alembic import op

revision = "0009"
down_revision = "0008"


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE starter_questions (
          id          bigserial PRIMARY KEY,
          document_id bigint NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
          chunk_id    bigint NOT NULL REFERENCES chunks(id) ON DELETE CASCADE,
          question    text NOT NULL CHECK (char_length(question) BETWEEN 1 AND 300),
          created_at  timestamptz NOT NULL DEFAULT now()
        )
        """
    )
    op.execute(
        "CREATE INDEX starter_questions_document ON starter_questions (document_id)"
    )
    op.execute(
        """
        CREATE TABLE starter_question_runs (
          id           bigserial PRIMARY KEY,
          document_id  bigint NOT NULL UNIQUE REFERENCES documents(id) ON DELETE CASCADE,
          processed_at timestamptz,
          generated    int NOT NULL DEFAULT 0,
          kept         int NOT NULL DEFAULT 0,
          failed_attempts int NOT NULL DEFAULT 0,
          CONSTRAINT starter_question_runs_failed_attempts_check
            CHECK (failed_attempts BETWEEN 0 AND 3),
          CONSTRAINT starter_question_runs_processed_check
            CHECK (processed_at IS NOT NULL OR failed_attempts < 3)
        )
        """
    )
    op.execute(
        "ALTER TABLE jobs DROP CONSTRAINT jobs_kind_check,"
        " ADD CONSTRAINT jobs_kind_check"
        " CHECK (kind IN ('recheck_all', 'starter_questions'))"
    )


def downgrade() -> None:
    op.execute("DELETE FROM jobs WHERE kind = 'starter_questions'")
    op.execute(
        "ALTER TABLE jobs DROP CONSTRAINT jobs_kind_check,"
        " ADD CONSTRAINT jobs_kind_check CHECK (kind IN ('recheck_all'))"
    )
    op.execute("DROP TABLE starter_question_runs")
    op.execute("DROP TABLE starter_questions")
