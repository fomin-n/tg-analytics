from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models.channel import Channel
from app.services.channel_config import load_channel_configs

logger = get_logger(__name__)


def sync_channels(db: Session) -> list[Channel]:
    """Upsert channels from channels.yaml into the database."""
    configs = load_channel_configs()
    synced: list[Channel] = []

    for cfg in configs:
        channel = db.query(Channel).filter(Channel.username == cfg.username).first()
        if channel is None:
            channel = Channel(
                username=cfg.username,
                url=cfg.url,
                display_name=cfg.display_name,
                enabled=cfg.enabled,
            )
            db.add(channel)
            logger.info(f"Created channel: {cfg.username}")
        else:
            channel.url = cfg.url
            channel.display_name = cfg.display_name
            channel.enabled = cfg.enabled
            logger.info(f"Updated channel: {cfg.username}")

        synced.append(channel)

    db.commit()
    logger.info(f"Synced {len(synced)} channels")
    return synced
