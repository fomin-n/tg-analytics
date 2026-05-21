from typing import Optional

import numpy as np
from sentence_transformers import SentenceTransformer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.logging import get_logger
from app.models.post import Post
from app.models.post_embedding import PostEmbedding

logger = get_logger(__name__)

# E5-family models require a task prefix for meaningful embeddings.
_E5_MODELS = frozenset(
    [
        "intfloat/multilingual-e5-small",
        "intfloat/multilingual-e5-base",
        "intfloat/multilingual-e5-large",
        "intfloat/e5-small-v2",
        "intfloat/e5-base-v2",
        "intfloat/e5-large-v2",
    ]
)

_model: Optional[SentenceTransformer] = None


def get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        logger.info(f"Loading embedding model: {settings.embedding_model}")
        _model = SentenceTransformer(
            settings.embedding_model,
            trust_remote_code=settings.embedding_trust_remote_code,
        )
        if settings.embedding_max_seq_length is not None:
            _model.max_seq_length = settings.embedding_max_seq_length
            logger.info(f"Set max_seq_length={settings.embedding_max_seq_length}")
    return _model


def _maybe_prefix(texts: list[str]) -> list[str]:
    """Add 'passage: ' prefix for E5 models that require it."""
    if settings.embedding_model in _E5_MODELS:
        return [f"passage: {t}" for t in texts]
    return texts


def embed_texts(texts: list[str]) -> np.ndarray:
    model = get_model()
    prefixed = _maybe_prefix(texts)
    return model.encode(
        prefixed,
        show_progress_bar=False,
        batch_size=32,
        normalize_embeddings=settings.embedding_normalize,
    )


def process_post_embeddings(db: Session, batch_size: int = 64) -> int:
    """Generate embeddings for posts that don't have one yet (for the current model)."""
    posts_without_embedding = (
        db.query(Post)
        .outerjoin(PostEmbedding, Post.id == PostEmbedding.post_id)
        .filter(PostEmbedding.id == None)  # noqa: E711
        .filter(Post.text != None)  # noqa: E711
        .filter(Post.text != "")
        .all()
    )

    if not posts_without_embedding:
        logger.info("No posts need embedding")
        return 0

    logger.info(f"Embedding {len(posts_without_embedding)} posts")
    total = 0

    for i in range(0, len(posts_without_embedding), batch_size):
        batch = posts_without_embedding[i : i + batch_size]
        texts = [p.text for p in batch]
        vectors = embed_texts(texts)

        for post, vec in zip(batch, vectors):
            embedding = PostEmbedding(
                post_id=post.id,
                model_name=settings.embedding_model,
                embedding=vec.tolist(),
            )
            db.add(embedding)

        db.commit()
        total += len(batch)
        logger.info(f"Embedded {total}/{len(posts_without_embedding)} posts")

    return total
