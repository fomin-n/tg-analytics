"""python -m app.workers.process_embeddings"""
from app.core.logging import setup_logging
from app.db.engine import SessionLocal
from app.services.embeddings import process_post_embeddings

if __name__ == "__main__":
    setup_logging()
    db = SessionLocal()
    try:
        count = process_post_embeddings(db)
        print(f"Embedded {count} posts")
    finally:
        db.close()
