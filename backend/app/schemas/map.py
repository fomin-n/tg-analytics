from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class MapPointOut(BaseModel):
    channel_id: int
    username: str
    display_name: str
    x: float
    y: float
    previous_x: Optional[float] = None
    previous_y: Optional[float] = None
    summary: Optional[str] = None
    posts_count: int
    window_start: datetime
    window_end: datetime

    model_config = {"from_attributes": True}


class MapResponse(BaseModel):
    window: str
    date: str
    points: list[MapPointOut]
