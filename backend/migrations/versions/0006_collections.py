"""collections and document_collections

Revision ID: 0006
Revises: 0005
"""

from alembic import op

revision = "0006"
down_revision = "0005"


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE collections (
          id         bigserial PRIMARY KEY,
          public_id  text UNIQUE NOT NULL,
          name       text NOT NULL CHECK (char_length(name) BETWEEN 1 AND 100
                                          AND name = btrim(name)),
          created_at timestamptz NOT NULL DEFAULT now(),
          updated_at timestamptz NOT NULL DEFAULT now()
        )
        """
    )
    op.execute(
        "CREATE UNIQUE INDEX collections_name_lower ON collections (lower(name))"
    )
    op.execute(
        """
        CREATE TABLE document_collections (
          id            bigserial PRIMARY KEY,
          document_id   bigint NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
          collection_id bigint NOT NULL REFERENCES collections(id) ON DELETE CASCADE,
          UNIQUE (document_id, collection_id)
        )
        """
    )
    op.execute(
        "CREATE INDEX document_collections_collection"
        " ON document_collections (collection_id)"
    )


def downgrade() -> None:
    op.execute("DROP TABLE document_collections")
    op.execute("DROP TABLE collections")
