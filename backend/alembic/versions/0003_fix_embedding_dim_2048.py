"""fix embedding vector dimension to 2048

Revision ID: 0003
Revises: 0002
Create Date: 2026-05-20 00:00:00.000000

ai-sage/Giga-Embeddings-instruct outputs 2048-dim vectors, not 1024.
No data to preserve (0002 already cleared post_embeddings).
"""
from alembic import op
from pgvector.sqlalchemy import Vector

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

NEW_DIM = 2048
OLD_DIM = 1024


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
    op.execute("DELETE FROM map_points")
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
