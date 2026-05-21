from pathlib import Path
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict

_BACKEND_DIR = Path(__file__).parent.parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "postgresql+psycopg://postgres:postgres@db:5432/telegram_semantic_map"

    telegram_api_id: Optional[int] = None
    telegram_api_hash: Optional[str] = None
    telegram_session_name: str = "telegram_semantic_map"

    # Embedding model settings.
    # For intfloat/multilingual-e5-* models a "passage: " prefix is added automatically.
    embedding_model: str = "intfloat/multilingual-e5-small"
    # Set to true for models that ship custom modeling code (e.g. ai-sage/Giga-Embeddings-instruct).
    embedding_trust_remote_code: bool = False
    # Whether to L2-normalize output vectors. Keep true when using cosine similarity / UMAP cosine.
    embedding_normalize: bool = True
    # Override the model's default max input token length. None = use model default.
    embedding_max_seq_length: Optional[int] = None

    # Max recent posts to use per channel when building the channel-map vector.
    max_posts_per_channel: int = 200

    # 2D projection method: "umap" (preferred) or "pca" (fallback).
    projection_method: str = "umap"

    # Where the built channel-map JSON is cached.
    channel_map_cache_path: Path = _BACKEND_DIR / "data" / "channel_map.json"

    llm_provider: str = "none"  # none | openai | mistral
    llm_api_key: Optional[str] = None
    llm_model: Optional[str] = None
    llm_base_url: Optional[str] = None

    admin_token: str = "change-me"

    channels_config_path: Path = _BACKEND_DIR / "config" / "channels.yaml"

    def require_telegram_credentials(self) -> None:
        if not self.telegram_api_id or not self.telegram_api_hash:
            raise RuntimeError(
                "TELEGRAM_API_ID and TELEGRAM_API_HASH must be set in environment variables. "
                "Get them from https://my.telegram.org/apps"
            )


settings = Settings()
