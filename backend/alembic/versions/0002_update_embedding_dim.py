"""update embedding vector dimension to 1024

Revision ID: 0002
Revises: 0001
Create Date: 2026-05-20 00:00:00.000000

Clears all post_embeddings and channel_windows embeddings (they used the old
model at 384 dims), then alters both vector columns to 1024 dims for
ai-sage/Giga-Embeddings-instruct. Run process_embeddings and
build_channel_map after applying this migration.
"""
from alembic import op
from pgvector.sqlalchemy import Vector
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

NEW_DIM = 1024
OLD_DIM = 384


def upgrade() -> None:
    op.execute("DELETE FROM post_embeddings")
    op.execute("DELETE FROM map_points")
    op.execute("DELETE FROM channel_windows")

    op.alter_column(
        "post_embeddings",
        "embedding",
        type_=Vector(NEW_DIM),
        existing_type=Vector(OLD_DIM),
        existing_nullable=True,
    )
    op.alter_column(
        "channel_windows",
        "embedding",
        type_=Vector(NEW_DIM),
        existing_type=Vector(OLD_DIM),
        existing_nullable=True,
    )


def downgrade() -> None:
    op.execute("DELETE FROM post_embeddings")
    op.execute("DELETE FROM channel_windows")

    op.alter_column(
        "post_embeddings",
        "embedding",
        type_=Vector(OLD_DIM),
        existing_type=Vector(NEW_DIM),
        existing_nullable=True,
    )
    op.alter_column(
        "channel_windows",
        "embedding",
        type_=Vector(OLD_DIM),
        existing_type=Vector(NEW_DIM),
        existing_nullable=True,
    )
