"""
Optional LLM-based channel-window summaries.
If LLM_PROVIDER is 'none' or LLM_API_KEY is missing, this is a no-op.
"""
import httpx
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.logging import get_logger
from app.models.channel_window import ChannelWindow
from app.models.post import Post

logger = get_logger(__name__)

_SUMMARY_PROMPT = """You are analyzing posts from a Telegram channel. Write a short, neutral summary (2-4 sentences) of the main topics and dominant framing in the following posts. Base the summary only on the provided content.

Posts:
{posts_text}

Summary:"""


def _call_openai_compatible(text: str) -> str:
    """Call an OpenAI-compatible chat completion endpoint."""
    headers = {
        "Authorization": f"Bearer {settings.llm_api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": settings.llm_model or "gpt-4o-mini",
        "messages": [{"role": "user", "content": text}],
        "max_tokens": 200,
        "temperature": 0.3,
    }
    provider_urls = {
        "openai": "https://api.openai.com/v1",
        "mistral": "https://api.mistral.ai/v1",
    }
    base_url = settings.llm_base_url or provider_urls.get(settings.llm_provider, "https://api.openai.com/v1")
    resp = httpx.post(f"{base_url}/chat/completions", json=payload, headers=headers, timeout=30)
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"].strip()


def generate_summary(posts_text: str) -> str:
    prompt = _SUMMARY_PROMPT.format(posts_text=posts_text[:8000])
    return _call_openai_compatible(prompt)


def process_summaries(db: Session, max_posts_per_window: int = 20) -> int:
    """Generate summaries for channel windows that have no summary yet."""
    if settings.llm_provider == "none" or not settings.llm_api_key:
        logger.info("LLM not configured — skipping summary generation")
        return 0

    windows = (
        db.query(ChannelWindow)
        .filter(ChannelWindow.summary == None)  # noqa: E711
        .filter(ChannelWindow.posts_count > 0)
        .all()
    )

    logger.info(f"Generating summaries for {len(windows)} windows")
    done = 0

    for window in windows:
        try:
            posts = (
                db.query(Post)
                .filter(Post.channel_id == window.channel_id)
                .filter(Post.posted_at >= window.window_start)
                .filter(Post.posted_at < window.window_end)
                .filter(Post.text != None)  # noqa: E711
                .order_by(Post.posted_at.desc())
                .limit(max_posts_per_window)
                .all()
            )

            if not posts:
                continue

            combined = "\n\n---\n\n".join(p.text for p in posts if p.text)
            summary = generate_summary(combined)

            window.summary = summary
            window.summary_model = settings.llm_model or "unknown"
            db.commit()
            done += 1
            logger.info(f"Generated summary for window id={window.id}")
        except Exception as e:
            logger.error(f"Failed to generate summary for window id={window.id}: {e}")
            db.rollback()

    return done
