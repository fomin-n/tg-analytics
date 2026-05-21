from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.logging import get_logger
from app.db.engine import get_db
from app.services.channel_map import build_channel_map, get_cached_channel_map

logger = get_logger(__name__)
router = APIRouter(tags=["channel-map"])


@router.get("/api/channel-map")
def channel_map() -> dict:
    """
    Return the pre-built channel map from cache.
    Run `python -m app.workers.build_channel_map` (or POST /api/admin/build-channel-map)
    to generate it first.
    """
    data = get_cached_channel_map()
    if data is None:
        raise HTTPException(
            status_code=503,
            detail=(
                "Channel map not built yet. "
                "Run: python -m app.workers.build_channel_map  "
                "or POST /api/admin/build-channel-map with x-admin-token header."
            ),
        )
    return data


@router.post("/api/admin/build-channel-map")
def trigger_build_channel_map(
    x_admin_token: str = Header(...),
    db: Session = Depends(get_db),
) -> dict:
    """Rebuild the channel map. Protected by admin token."""
    if x_admin_token != settings.admin_token:
        raise HTTPException(status_code=403, detail="Invalid admin token")
    try:
        result = build_channel_map(db)
        return {
            "status": "ok",
            "channels_count": result["meta"]["channels_count"],
            "skipped": result["meta"]["skipped_channels"],
            "generated_at": result["meta"]["generated_at"],
        }
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
