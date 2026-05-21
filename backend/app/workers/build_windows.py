"""python -m app.workers.build_windows"""
import sys
from datetime import datetime, timezone

from app.core.logging import setup_logging
from app.db.engine import SessionLocal
from app.services.windows import build_windows_for_date, build_windows_range

if __name__ == "__main__":
    setup_logging()
    db = SessionLocal()
    try:
        if len(sys.argv) == 3:
            # build_windows.py YYYY-MM-DD YYYY-MM-DD
            start = datetime.fromisoformat(sys.argv[1]).replace(tzinfo=timezone.utc)
            end = datetime.fromisoformat(sys.argv[2]).replace(tzinfo=timezone.utc)
            count = build_windows_range(db, start, end)
        else:
            date = (
                datetime.fromisoformat(sys.argv[1]).replace(tzinfo=timezone.utc)
                if len(sys.argv) > 1
                else datetime.now(timezone.utc)
            )
            count = build_windows_for_date(db, date)
        print(f"Created/updated {count} windows")
    finally:
        db.close()
