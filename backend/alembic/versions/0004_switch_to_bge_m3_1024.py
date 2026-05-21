"""switch to BAAI/bge-m3, resize vector to 1024

Revision ID: 0004
Revises: 0003
Create Date: 2026-05-21 00:00:00.000000

ai-sage/Giga-Embeddings-instruct is too slow for CPU (>10 min/batch).
Switching to BAAI/bge-m3 (1024-dim) which runs fast on CPU with similar
Russian embedding quality.
"""
from alembic import op
from pgvector.sqlalchemy import Vector

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

NEW_DIM = 1024
OLD_DIM = 2048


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
