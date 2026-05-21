from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class PostOut(BaseModel):
    id: int
    telegram_message_id: int
    posted_at: Optional[datetime]
    text: Optional[str]
    views: Optional[int]
    forwards: Optional[int]
    url: Optional[str] = None

    model_config = {"from_attributes": True}


class ChannelSummaryOut(BaseModel):
    channel_id: int
    username: str
    display_name: str
    window_type: str
    window_start: datetime
    window_end: datetime
    posts_count: int
    summary: Optional[str]
    summary_model: Optional[str]
