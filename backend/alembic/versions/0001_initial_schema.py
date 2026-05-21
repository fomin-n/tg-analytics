"""initial schema

Revision ID: 0001
Revises:
Create Date: 2026-05-19 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

EMBEDDING_DIM = 384


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    op.create_table(
        "channels",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("username", sa.String(255), nullable=False, unique=True),
        sa.Column("url", sa.String(512), nullable=False),
        sa.Column("display_name", sa.String(255), nullable=False),
        sa.Column("enabled", sa.Boolean, nullable=False, server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "posts",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("channel_id", sa.Integer, sa.ForeignKey("channels.id"), nullable=False),
        sa.Column("telegram_message_id", sa.BigInteger, nullable=False),
        sa.Column("posted_at", sa.DateTime(timezone=True)),
        sa.Column("text", sa.Text),
        sa.Column("views", sa.Integer),
        sa.Column("forwards", sa.Integer),
        sa.Column("reactions_json", sa.JSON),
        sa.Column("raw_json", sa.JSON),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("channel_id", "telegram_message_id", name="uq_post_channel_message"),
    )
    op.create_index("ix_posts_channel_id", "posts", ["channel_id"])
    op.create_index("ix_posts_posted_at", "posts", ["posted_at"])

    op.create_table(
        "post_embeddings",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("post_id", sa.Integer, sa.ForeignKey("posts.id"), nullable=False, unique=True),
        sa.Column("model_name", sa.String(255), nullable=False),
        sa.Column("embedding", Vector(EMBEDDING_DIM)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_post_embeddings_post_id", "post_embeddings", ["post_id"])

    op.create_table(
        "channel_windows",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("channel_id", sa.Integer, sa.ForeignKey("channels.id"), nullable=False),
        sa.Column("window_type", sa.String(10), nullable=False),
        sa.Column("window_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("window_end", sa.DateTime(timezone=True), nullable=False),
        sa.Column("posts_count", sa.Integer, default=0),
        sa.Column("embedding", Vector(EMBEDDING_DIM)),
        sa.Column("summary", sa.Text),
        sa.Column("summary_model", sa.String(255)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_channel_windows_channel_id", "channel_windows", ["channel_id"])

    op.create_table(
        "map_points",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("channel_window_id", sa.Integer, sa.ForeignKey("channel_windows.id"), nullable=False),
        sa.Column("projection_model_version", sa.String(50), nullable=False),
        sa.Column("x", sa.Float, nullable=False),
        sa.Column("y", sa.Float, nullable=False),
        sa.Column("cluster_id", sa.Integer),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_map_points_channel_window_id", "map_points", ["channel_window_id"])


def downgrade() -> None:
    op.drop_table("map_points")
    op.drop_table("channel_windows")
    op.drop_table("post_embeddings")
    op.drop_table("posts")
    op.drop_table("channels")
