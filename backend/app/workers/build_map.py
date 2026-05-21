"""python -m app.workers.build_map"""
from app.core.logging import setup_logging
from app.db.engine import SessionLocal
from app.services.projection import build_all_windows_map

if __name__ == "__main__":
    setup_logging()
    db = SessionLocal()
    try:
        build_all_windows_map(db)
    finally:
        db.close()
