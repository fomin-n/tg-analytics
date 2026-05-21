from datetime import datetime
from typing import Optional

from sqlalchemy import String, Integer, Float, ForeignKey, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class MapPoint(Base):
    __tablename__ = "map_points"

    id: Mapped[int] = mapped_column(primary_key=True)
    channel_window_id: Mapped[int] = mapped_column(ForeignKey("channel_windows.id"), nullable=False, index=True)
    projection_model_version: Mapped[str] = mapped_column(String(50), nullable=False)
    x: Mapped[float] = mapped_column(Float, nullable=False)
    y: Mapped[float] = mapped_column(Float, nullable=False)
    cluster_id: Mapped[Optional[int]] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    channel_window: Mapped["ChannelWindow"] = relationship("ChannelWindow", back_populates="map_points")  # noqa: F821
