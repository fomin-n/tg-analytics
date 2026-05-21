"""
Channel-map service: build one 2D point per Telegram channel.

Pipeline:
  1. Per channel, load the N most recent post embeddings.
  2. Mean-pool → one normalized vector per channel.
  3. Project all channel vectors to 2D with UMAP (cosine) or PCA fallback.
  4. Cache the result to JSON so the API doesn't recompute on every request.
"""

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import numpy as np
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.logging import get_logger
from app.models.channel import Channel
from app.models.post import Post
from app.models.post_embedding import PostEmbedding

logger = get_logger(__name__)

# Minimum posts a channel must have before it is included in the map.
_MIN_POSTS = 1


def _load_cache() -> Optional[dict]:
    path = settings.channel_map_cache_path
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception as e:
            logger.warning(f"Could not read cache: {e}")
    return None


def _save_cache(data: dict) -> None:
    path = settings.channel_map_cache_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info(f"Saved channel map cache to {path}")


def _project_umap(vectors: np.ndarray, n_channels: int) -> np.ndarray:
    import umap  # local import — heavy dependency

    # n_neighbors must be < n_samples; scale conservatively for small datasets.
    n_neighbors = max(2, min(15, n_channels // 2))
    reducer = umap.UMAP(
        n_components=2,
        n_neighbors=n_neighbors,
        min_dist=0.15,
        metric="cosine",
        random_state=42,
        n_epochs=500,
    )
    return reducer.fit_transform(vectors)


def _project_pca(vectors: np.ndarray) -> np.ndarray:
    from sklearn.decomposition import PCA

    n_components = min(2, vectors.shape[0], vectors.shape[1])
    pca = PCA(n_components=n_components, random_state=42)
    coords = pca.fit_transform(vectors)
    if coords.shape[1] == 1:
        coords = np.hstack([coords, np.zeros((len(coords), 1))])
    return coords


def _clean_text(text: str) -> str:
    """Light cleaning: collapse whitespace, optionally strip URLs."""
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def build_channel_map(db: Session) -> dict:
    """
    Compute the channel map and write it to cache. Returns the result dict.
    Channels with fewer than _MIN_POSTS embeddings are skipped.
    """
    channels = db.query(Channel).filter(Channel.enabled == True).all()  # noqa: E712
    logger.info(f"Building channel map for {len(channels)} channels")

    channel_vectors: list[np.ndarray] = []
    channel_meta: list[dict] = []
    skipped: list[str] = []

    for channel in channels:
        rows = (
            db.query(PostEmbedding.embedding, Post.posted_at)
            .join(Post, PostEmbedding.post_id == Post.id)
            .filter(Post.channel_id == channel.id)
            .order_by(Post.posted_at.desc())
            .limit(settings.max_posts_per_channel)
            .all()
        )

        if len(rows) < _MIN_POSTS:
            logger.warning(f"[{channel.username}] only {len(rows)} embeddings — skipping")
            skipped.append(channel.username)
            continue

        embeddings = np.array([r.embedding for r in rows], dtype=np.float32)
        vec = embeddings.mean(axis=0)
        norm = np.linalg.norm(vec)
        if norm > 0:
            vec /= norm

        last_post_at = rows[0].posted_at

        channel_vectors.append(vec)
        channel_meta.append(
            {
                "id": channel.username,
                "handle": channel.username,
                "title": channel.display_name,
                "url": channel.url,
                "posts_count": len(rows),
                "last_post_at": last_post_at.isoformat() if last_post_at else None,
            }
        )

    n = len(channel_vectors)
    if n < 2:
        raise ValueError(
            f"Need at least 2 channels with embeddings to build the map. "
            f"Only {n} qualify. Skipped: {skipped}. "
            f"Run: python -m app.workers.ingest_posts && python -m app.workers.process_embeddings"
        )

    vectors = np.array(channel_vectors, dtype=np.float32)
    method = settings.projection_method

    try:
        if method == "umap":
            coords = _project_umap(vectors, n)
        else:
            coords = _project_pca(vectors)
        logger.info(f"Projected {n} channels with {method}")
    except Exception as e:
        logger.warning(f"{method} projection failed ({e}), falling back to PCA")
        coords = _project_pca(vectors)
        method = "pca_fallback"

    points = [
        {**meta, "x": float(x), "y": float(y)}
        for meta, (x, y) in zip(channel_meta, coords)
    ]

    result = {
        "points": points,
        "meta": {
            "embedding_model": settings.embedding_model,
            "projection": method,
            "aggregation": f"mean_pooling_over_last_{settings.max_posts_per_channel}_posts",
            "channels_count": n,
            "skipped_channels": skipped,
            "generated_at": datetime.now(timezone.utc).isoformat(),
        },
    }

    _save_cache(result)
    logger.info(f"Channel map built: {n} channels, {len(skipped)} skipped")
    return result


def get_cached_channel_map() -> Optional[dict]:
    """Return the cached channel map, or None if not built yet."""
    return _load_cache()
