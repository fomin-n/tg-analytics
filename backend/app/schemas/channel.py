from datetime import datetime
from pydantic import BaseModel


class ChannelOut(BaseModel):
    id: int
    username: str
    url: str
    display_name: str
    enabled: bool

    model_config = {"from_attributes": True}
