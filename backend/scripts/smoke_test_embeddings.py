"""Smoke test: load the configured embedding model and embed a few Russian sentences.

Usage (inside the backend container or a local venv):
    python backend/scripts/smoke_test_embeddings.py

Exits with code 1 on failure.
"""
import sys
import os

# Allow running from the repo root without installing the package.
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.services.embeddings import embed_texts, get_model
from app.core.config import settings

TEXTS = [
    "Президент провёл совещание по вопросам экономики.",
    "Команда разработчиков выпустила новую версию программного обеспечения.",
    "Погода в Москве на этой неделе будет облачной с небольшим дождём.",
]


def main() -> None:
    print(f"Model : {settings.embedding_model}")
    print(f"Trust remote code : {settings.embedding_trust_remote_code}")
    print(f"Normalize         : {settings.embedding_normalize}")
    print(f"Max seq length    : {settings.embedding_max_seq_length}")
    print()

    model = get_model()
    actual_dim = model.get_sentence_embedding_dimension()
    print(f"Embedding dim     : {actual_dim}")
    print()

    vectors = embed_texts(TEXTS)
    assert vectors.shape == (len(TEXTS), actual_dim), (
        f"Unexpected shape {vectors.shape}, expected ({len(TEXTS)}, {actual_dim})"
    )

    for text, vec in zip(TEXTS, vectors):
        norm = (vec ** 2).sum() ** 0.5
        print(f"  [{norm:.4f}] {text[:60]}")

    print(f"\nOK — embedded {len(TEXTS)} texts, shape {vectors.shape}.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"\nFAIL: {exc}", file=sys.stderr)
        sys.exit(1)
