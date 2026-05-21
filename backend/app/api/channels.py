from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.engine import get_db
from app.models.channel import Channel
from app.models.channel_window import ChannelWindow
from app.models.post import Post
from app.schemas.channel import ChannelOut
from app.schemas.post import ChannelSummaryOut, PostOut

router = APIRouter(prefix="/api/channels", tags=["channels"])


@router.get("", response_model=list[ChannelOut])
def list_channels(db: Session = Depends(get_db)) -> list[Channel]:
    return db.query(Channel).filter(Channel.enabled == True).all()  # noqa: E712


@router.get("/{channel_id}/summary", response_model=ChannelSummaryOut)
def get_channel_summary(
    channel_id: int,
    window: str = Query("7d", pattern="^(1d|7d|30d)$"),
    date: Optional[str] = Query(None),
    db: Session = Depends(get_db),
) -> ChannelSummaryOut:
    channel = db.query(Channel).filter(Channel.id == channel_id).first()
    if not channel:
        raise HTTPException(status_code=404, detail="Channel not found")

    anchor = datetime.fromisoformat(date).replace(tzinfo=timezone.utc) if date else datetime.now(timezone.utc)
    anchor_midnight = datetime(anchor.year, anchor.month, anchor.day, tzinfo=timezone.utc)
    window_end_exact = anchor_midnight + timedelta(days=1)

    cw = (
        db.query(ChannelWindow)
        .filter(ChannelWindow.channel_id == channel_id)
        .filter(ChannelWindow.window_type == window)
        .filter(ChannelWindow.window_end == window_end_exact)
        .first()
    )

    if not cw:
        raise HTTPException(status_code=404, detail="No window data for this channel/date/window combination")

    return ChannelSummaryOut(
        channel_id=channel.id,
        username=channel.username,
        display_name=channel.display_name,
        window_type=cw.window_type,
        window_start=cw.window_start,
        window_end=cw.window_end,
        posts_count=cw.posts_count,
        summary=cw.summary,
        summary_model=cw.summary_model,
    )


@router.get("/{channel_id}/posts", response_model=list[PostOut])
def get_channel_posts(
    channel_id: int,
    window: str = Query("7d", pattern="^(1d|7d|30d)$"),
    date: Optional[str] = Query(None),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[PostOut]:
    channel = db.query(Channel).filter(Channel.id == channel_id).first()
    if not channel:
        raise HTTPException(status_code=404, detail="Channel not found")

    anchor = datetime.fromisoformat(date).replace(tzinfo=timezone.utc) if date else datetime.now(timezone.utc)
    anchor_midnight = datetime(anchor.year, anchor.month, anchor.day, tzinfo=timezone.utc)
    window_end_exact = anchor_midnight + timedelta(days=1)

    cw = (
        db.query(ChannelWindow)
        .filter(ChannelWindow.channel_id == channel_id)
        .filter(ChannelWindow.window_type == window)
        .filter(ChannelWindow.window_end == window_end_exact)
        .first()
    )

    if not cw:
        return []

    posts = (
        db.query(Post)
        .filter(Post.channel_id == channel_id)
        .filter(Post.posted_at >= cw.window_start)
        .filter(Post.posted_at < cw.window_end)
        .order_by(Post.posted_at.desc())
        .limit(limit)
        .all()
    )

    return [
        PostOut(
            id=p.id,
            telegram_message_id=p.telegram_message_id,
            posted_at=p.posted_at,
            text=p.text,
            views=p.views,
            forwards=p.forwards,
            url=f"https://t.me/{channel.username}/{p.telegram_message_id}",
        )
        for p in posts
    ]
