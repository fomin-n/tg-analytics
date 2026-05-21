"""
Scheduled worker — runs all pipeline steps on a cron-like loop.
Start with: python -m app.workers.scheduler
"""
import asyncio
import time
from datetime import datetime, timezone

from apscheduler.schedulers.blocking import BlockingScheduler

from app.core.logging import setup_logging, get_logger
from app.db.engine import SessionLocal
from app.services.channel_sync import sync_channels
from app.services.ingestion import ingest_all_channels
from app.services.embeddings import process_post_embeddings
from app.services.windows import build_windows_for_date
from app.services.projection import build_all_windows_map
from app.services.summaries import process_summaries

logger = get_logger(__name__)


def run_full_pipeline() -> None:
    logger.info("=== Pipeline run started ===")
    db = SessionLocal()
    try:
        sync_channels(db)
        asyncio.run(ingest_all_channels(db))
        process_post_embeddings(db)
        build_windows_for_date(db, datetime.now(timezone.utc))
        build_all_windows_map(db)
        process_summaries(db)
    except Exception as e:
        logger.error(f"Pipeline error: {e}", exc_info=True)
    finally:
        db.close()
    logger.info("=== Pipeline run complete ===")


if __name__ == "__main__":
    setup_logging()
    scheduler = BlockingScheduler()
    # Run immediately on start, then every 60 minutes
    scheduler.add_job(run_full_pipeline, "interval", minutes=60, next_run_time=datetime.now())
    logger.info("Scheduler starting — pipeline runs every 60 minutes")
    scheduler.start()
