import asyncio
import json
import time
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session
from telethon import TelegramClient
from telethon.errors import FloodWaitError, ChannelPrivateError
from telethon.tl.types import Message, MessageReactions

from app.core.config import settings
from app.core.logging import get_logger
from app.models.channel import Channel
from app.models.post import Post

logger = get_logger(__name__)

# Fetch at most this many messages per channel per run
MAX_MESSAGES_PER_RUN = 500
RATE_LIMIT_SLEEP = 1.0  # seconds between channel requests


def _extract_reactions(reactions: Optional[MessageReactions]) -> Optional[dict]:
    if reactions is None:
        return None
    try:
        result: dict[str, int] = {}
        for r in reactions.results:
            emoji = getattr(r.reaction, "emoticon", str(r.reaction))
            result[emoji] = r.count
        return result
    except Exception:
        return None


async def _fetch_posts_for_channel(
    client: TelegramClient,
    channel: Channel,
    db: Session,
    limit: int = MAX_MESSAGES_PER_RUN,
) -> int:
    """Fetch and store new posts for a channel. Returns count of new posts."""
    # Find the most recent message id we have, to do incremental ingestion
    last_post = (
        db.query(Post)
        .filter(Post.channel_id == channel.id)
        .order_by(Post.telegram_message_id.desc())
        .first()
    )
    min_id = last_post.telegram_message_id if last_post else 0

    new_count = 0
    try:
        # First run: fetch most recent messages (newest first, no min_id).
        # Incremental: fetch forward from last seen ID (oldest first within new range).
        if min_id > 0:
            iter_kwargs = {"limit": limit, "min_id": min_id, "reverse": True}
        else:
            iter_kwargs = {"limit": limit, "reverse": False}

        async for message in client.iter_messages(channel.username, **iter_kwargs):
            if not isinstance(message, Message):
                continue

            text = message.text or message.message or ""
            if not text.strip():
                # Skip empty/media-only messages
                continue

            raw = json.loads(message.to_json())
            reactions = _extract_reactions(message.reactions)

            post = Post(
                channel_id=channel.id,
                telegram_message_id=message.id,
                posted_at=message.date,
                text=text,
                views=message.views,
                forwards=message.forwards,
                reactions_json=reactions,
                raw_json=raw,
            )
            db.merge(post)
            new_count += 1

        db.commit()
        logger.info(f"[{channel.username}] Fetched {new_count} new posts")
    except FloodWaitError as e:
        logger.warning(f"[{channel.username}] FloodWait: sleeping {e.seconds}s")
        await asyncio.sleep(e.seconds)
    except ChannelPrivateError:
        logger.error(f"[{channel.username}] Channel is private, skipping")
    except Exception as e:
        logger.error(f"[{channel.username}] Error during ingestion: {e}")
        db.rollback()

    return new_count


async def ingest_all_channels(db: Session) -> None:
    settings.require_telegram_credentials()

    client = TelegramClient(
        settings.telegram_session_name,
        settings.telegram_api_id,
        settings.telegram_api_hash,
    )

    channels = db.query(Channel).filter(Channel.enabled == True).all()  # noqa: E712
    logger.info(f"Starting ingestion for {len(channels)} channels")

    async with client:
        for channel in channels:
            logger.info(f"Ingesting channel: {channel.username}")
            await _fetch_posts_for_channel(client, channel, db)
            await asyncio.sleep(RATE_LIMIT_SLEEP)

    logger.info("Ingestion complete")
