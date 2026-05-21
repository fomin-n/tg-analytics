"""python -m app.workers.build_channel_map"""
from app.core.logging import setup_logging, get_logger
from app.db.engine import SessionLocal
from app.services.channel_map import build_channel_map

logger = get_logger(__name__)

if __name__ == "__main__":
    setup_logging()
    db = SessionLocal()
    try:
        result = build_channel_map(db)
        meta = result["meta"]
        logger.info(
            f"Done: {meta['channels_count']} channels, "
            f"projection={meta['projection']}, "
            f"skipped={meta['skipped_channels']}"
        )
    except Exception as e:
        logger.error(f"Failed to build channel map: {e}")
        raise
    finally:
        db.close()
