from datetime import datetime, timedelta, timezone
from typing import Optional

import numpy as np
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models.channel import Channel
from app.models.channel_window import ChannelWindow
from app.models.post import Post
from app.models.post_embedding import PostEmbedding

logger = get_logger(__name__)

WINDOW_DAYS = {"1d": 1, "7d": 7, "30d": 30}


def _window_bounds(anchor_date: datetime, days: int) -> tuple[datetime, datetime]:
    """Return [window_start, window_end) for a window ending at the end of anchor_date."""
    end = datetime(anchor_date.year, anchor_date.month, anchor_date.day, tzinfo=timezone.utc) + timedelta(days=1)
    start = end - timedelta(days=days)
    return start, end


def _mean_pool(vectors: list[list[float]]) -> np.ndarray:
    arr = np.array(vectors, dtype=np.float32)
    mean = arr.mean(axis=0)
    norm = np.linalg.norm(mean)
    if norm > 0:
        mean = mean / norm
    return mean


def build_windows_for_date(db: Session, anchor_date: datetime) -> int:
    """Build / update channel_windows for all enabled channels for the given date."""
    channels = db.query(Channel).filter(Channel.enabled == True).all()  # noqa: E712
    created = 0

    for channel in channels:
        for window_type, days in WINDOW_DAYS.items():
            start, end = _window_bounds(anchor_date, days)

            # Collect post embeddings within the window
            rows = (
                db.query(PostEmbedding.embedding)
                .join(Post, PostEmbedding.post_id == Post.id)
                .filter(Post.channel_id == channel.id)
                .filter(Post.posted_at >= start)
                .filter(Post.posted_at < end)
                .filter(PostEmbedding.embedding != None)  # noqa: E711
                .all()
            )

            posts_count = len(rows)
            if posts_count == 0:
                logger.debug(f"[{channel.username}] No posts for {window_type} ending {anchor_date.date()}, skipping")
                continue

            embedding = _mean_pool([r.embedding for r in rows])

            # Upsert the window record
            window = (
                db.query(ChannelWindow)
                .filter(ChannelWindow.channel_id == channel.id)
                .filter(ChannelWindow.window_type == window_type)
                .filter(ChannelWindow.window_start == start)
                .first()
            )
            if window is None:
                window = ChannelWindow(
                    channel_id=channel.id,
                    window_type=window_type,
                    window_start=start,
                    window_end=end,
                    posts_count=posts_count,
                    embedding=embedding.tolist(),
                )
                db.add(window)
                created += 1
            else:
                window.posts_count = posts_count
                window.embedding = embedding.tolist()

            logger.info(f"[{channel.username}] Built {window_type} window for {anchor_date.date()} ({posts_count} posts)")

    db.commit()
    return created


def build_windows_range(db: Session, start_date: datetime, end_date: datetime) -> int:
    """Build windows for every day in [start_date, end_date]."""
    total = 0
    current = start_date
    while current <= end_date:
        total += build_windows_for_date(db, current)
        current += timedelta(days=1)
    return total
