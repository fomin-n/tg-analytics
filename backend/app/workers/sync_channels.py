"""python -m app.workers.sync_channels"""
from app.core.logging import setup_logging
from app.db.engine import SessionLocal
from app.services.channel_sync import sync_channels

if __name__ == "__main__":
    setup_logging()
    db = SessionLocal()
    try:
        sync_channels(db)
    finally:
        db.close()
