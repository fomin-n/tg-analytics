from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.engine import get_db
from app.models.channel import Channel
from app.models.channel_window import ChannelWindow
from app.models.map_point import MapPoint
from app.schemas.map import MapPointOut, MapResponse
from app.services.projection import PROJECTION_VERSION

router = APIRouter(prefix="/api/map", tags=["map"])

WINDOW_DAYS = {"1d": 1, "7d": 7, "30d": 30}


def _prev_window_start(window_start: datetime, window_type: str) -> datetime:
    days = WINDOW_DAYS.get(window_type, 7)
    return window_start - timedelta(days=days)


@router.get("", response_model=MapResponse)
def get_map(
    window: str = Query("7d", pattern="^(1d|7d|30d)$"),
    date: Optional[str] = Query(None),
    db: Session = Depends(get_db),
) -> MapResponse:
    anchor = datetime.fromisoformat(date).replace(tzinfo=timezone.utc) if date else datetime.now(timezone.utc)
    anchor_date_str = anchor.strftime("%Y-%m-%d")

    # The canonical window for a given anchor date ends at midnight of anchor+1.
    # This matches the window built by build_windows_for_date(anchor).
    anchor_midnight = datetime(anchor.year, anchor.month, anchor.day, tzinfo=timezone.utc)
    window_end_exact = anchor_midnight + timedelta(days=1)

    current_windows = (
        db.query(ChannelWindow)
        .filter(ChannelWindow.window_type == window)
        .filter(ChannelWindow.window_end == window_end_exact)
        .all()
    )

    # Build lookup for quick channel access
    channel_ids = [cw.channel_id for cw in current_windows]
    channels = {c.id: c for c in db.query(Channel).filter(Channel.id.in_(channel_ids)).all()}

    # Build lookup for current map points
    current_window_ids = [cw.id for cw in current_windows]
    current_points = {
        mp.channel_window_id: mp
        for mp in db.query(MapPoint)
        .filter(MapPoint.channel_window_id.in_(current_window_ids))
        .filter(MapPoint.projection_model_version == PROJECTION_VERSION)
        .all()
    }

    # For each current window, find its previous equivalent window
    points_out: list[MapPointOut] = []
    for cw in current_windows:
        mp = current_points.get(cw.id)
        if mp is None:
            continue

        channel = channels.get(cw.channel_id)
        if channel is None:
            continue

        # Look up previous window
        prev_start = _prev_window_start(cw.window_start, window)
        prev_window = (
            db.query(ChannelWindow)
            .filter(ChannelWindow.channel_id == cw.channel_id)
            .filter(ChannelWindow.window_type == window)
            .filter(ChannelWindow.window_start == prev_start)
            .first()
        )

        prev_x: Optional[float] = None
        prev_y: Optional[float] = None
        if prev_window:
            prev_mp = (
                db.query(MapPoint)
                .filter(MapPoint.channel_window_id == prev_window.id)
                .filter(MapPoint.projection_model_version == PROJECTION_VERSION)
                .first()
            )
            if prev_mp:
                prev_x = prev_mp.x
                prev_y = prev_mp.y

        points_out.append(
            MapPointOut(
                channel_id=channel.id,
                username=channel.username,
                display_name=channel.display_name,
                x=mp.x,
                y=mp.y,
                previous_x=prev_x,
                previous_y=prev_y,
                summary=cw.summary,
                posts_count=cw.posts_count,
                window_start=cw.window_start,
                window_end=cw.window_end,
            )
        )

    return MapResponse(window=window, date=anchor_date_str, points=points_out)
