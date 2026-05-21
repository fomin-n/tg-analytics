"""Embed N most-recent posts per channel — fast bootstrap for the channel map.

Usage:
    docker compose exec backend python backend/scripts/embed_sample.py [N]

N defaults to 5. The channel map needs >= 3 embeddings per channel.
After this runs, execute build_channel_map to generate the map.
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from sqlalchemy import text
from app.db.engine import SessionLocal
from app.models.post_embedding import PostEmbedding
from app.services.embeddings import embed_texts, get_model
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

POSTS_PER_CHANNEL = int(sys.argv[1]) if len(sys.argv) > 1 else 5

db = SessionLocal()

rows = db.execute(text("""
    SELECT p.id, p.text
    FROM posts p
    LEFT JOIN post_embeddings pe ON pe.post_id = p.id
    WHERE pe.id IS NULL
      AND p.text IS NOT NULL AND p.text != ''
      AND p.channel_id IN (
          SELECT channel_id
          FROM (
              SELECT p2.channel_id, p2.id,
                     ROW_NUMBER() OVER (PARTITION BY p2.channel_id ORDER BY p2.posted_at DESC NULLS LAST) AS rn
              FROM posts p2
              WHERE p2.text IS NOT NULL AND p2.text != ''
          ) ranked
          WHERE rn <= :n
      )
    ORDER BY p.channel_id, p.posted_at DESC NULLS LAST
"""), {"n": POSTS_PER_CHANNEL}).fetchall()

if not rows:
    logger.info("All posts already embedded.")
    sys.exit(0)

logger.info(f"Embedding {len(rows)} posts ({POSTS_PER_CHANNEL} per channel, model: {settings.embedding_model})")

get_model()  # warm up once

BATCH = 32
total = 0
for i in range(0, len(rows), BATCH):
    batch = rows[i : i + BATCH]
    texts = [r.text for r in batch]
    vectors = embed_texts(texts)
    for row, vec in zip(batch, vectors):
        db.add(PostEmbedding(
            post_id=row.id,
            model_name=settings.embedding_model,
            embedding=vec.tolist(),
        ))
    db.commit()
    total += len(batch)
    logger.info(f"Embedded {total}/{len(rows)}")

logger.info("Done.")
