from datetime import datetime
from typing import Optional

from sqlalchemy import String, BigInteger, Integer, DateTime, ForeignKey, JSON, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Post(Base):
    __tablename__ = "posts"
    __table_args__ = (UniqueConstraint("channel_id", "telegram_message_id", name="uq_post_channel_message"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    channel_id: Mapped[int] = mapped_column(ForeignKey("channels.id"), nullable=False, index=True)
    telegram_message_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    posted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), index=True)
    text: Mapped[Optional[str]] = mapped_column(Text)
    views: Mapped[Optional[int]] = mapped_column(Integer)
    forwards: Mapped[Optional[int]] = mapped_column(Integer)
    reactions_json: Mapped[Optional[dict]] = mapped_column(JSON)
    raw_json: Mapped[Optional[dict]] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    channel: Mapped["Channel"] = relationship("Channel", back_populates="posts")  # noqa: F821
    embedding: Mapped[Optional["PostEmbedding"]] = relationship("PostEmbedding", back_populates="post", uselist=False)  # noqa: F821
