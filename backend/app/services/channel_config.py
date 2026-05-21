import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import yaml

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class ChannelConfig:
    username: str
    url: str
    display_name: str
    enabled: bool


_TG_PREFIXES = re.compile(
    r"^(?:https?://)?(?:t(?:elegram)?\.me/|@)",
    re.IGNORECASE,
)


def normalize_telegram_channel(value: str) -> str:
    """Return the canonical https://t.me/<username> URL for any Telegram handle variant."""
    value = value.strip().rstrip("/")
    username = _TG_PREFIXES.sub("", value)
    return f"https://t.me/{username}"


def _dedup_key(url: str) -> str:
    """Lowercase username extracted from a canonical URL, used for duplicate detection."""
    return url.split("/")[-1].lower()


def validate_no_duplicate_channels(channels: list[ChannelConfig]) -> None:
    """Raise ValueError loudly if any two channels resolve to the same username."""
    seen: dict[str, str] = {}
    duplicates: list[str] = []
    for ch in channels:
        key = _dedup_key(ch.url)
        if key in seen:
            duplicates.append(f"'{ch.url}' duplicates '{seen[key]}'")
        else:
            seen[key] = ch.url
    if duplicates:
        raise ValueError(
            f"Duplicate channels found in config ({len(duplicates)}):\n"
            + "\n".join(f"  {d}" for d in duplicates)
        )


def load_channel_configs(path: Optional[Path] = None) -> list[ChannelConfig]:
    config_path = path or settings.channels_config_path
    with open(config_path, "r") as f:
        data = yaml.safe_load(f)

    channels = []
    for item in data.get("channels", []):
        channels.append(
            ChannelConfig(
                username=item["username"],
                url=item["url"],
                display_name=item["display_name"],
                enabled=item.get("enabled", True),
            )
        )

    validate_no_duplicate_channels(channels)
    logger.info(f"Loaded {len(channels)} channel configs from {config_path}")
    return channels
