import asyncio
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.logging import get_logger
from app.db.engine import get_db
from app.services.channel_sync import sync_channels
from app.services.ingestion import ingest_all_channels
from app.services.embeddings import process_post_embeddings
from app.services.windows import build_windows_for_date
from app.services.projection import build_all_windows_map
from app.services.summaries import process_summaries

logger = get_logger(__name__)
router = APIRouter(prefix="/api/admin", tags=["admin"])


def verify_admin(x_admin_token: str = Header(...)) -> None:
    if x_admin_token != settings.admin_token:
        raise HTTPException(status_code=403, detail="Invalid admin token")


@router.post("/run-pipeline")
def run_pipeline(db: Session = Depends(get_db), _: None = Depends(verify_admin)) -> dict:
    """Run the full pipeline: sync → ingest → embed → windows → map → summaries."""
    logger.info("Admin: running full pipeline")
    sync_channels(db)
    asyncio.run(ingest_all_channels(db))
    process_post_embeddings(db)
    build_windows_for_date(db, datetime.now(timezone.utc))
    build_all_windows_map(db)
    process_summaries(db)
    return {"status": "ok", "message": "Pipeline complete"}
