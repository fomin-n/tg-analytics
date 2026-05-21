"""python -m app.workers.ingest_posts"""
import asyncio

from app.core.logging import setup_logging
from app.db.engine import SessionLocal
from app.services.ingestion import ingest_all_channels

if __name__ == "__main__":
    setup_logging()
    db = SessionLocal()
    try:
        asyncio.run(ingest_all_channels(db))
    finally:
        db.close()
