from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, Float, Index, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from ..database.db import Base


class RawHealthKitEvent(Base):
    __tablename__ = "raw_healthkit_events"
    __table_args__ = (
        Index("ix_raw_healthkit_events_event_type", "event_type"),
        Index("ix_raw_healthkit_events_start_time_utc", "start_time_utc"),
        Index("ix_raw_healthkit_events_end_time_utc", "end_time_utc"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_event_id: Mapped[str | None] = mapped_column(String(255), unique=True)
    event_type: Mapped[str] = mapped_column(String(100), nullable=False)
    start_time_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_time_utc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    timezone: Mapped[str | None] = mapped_column(String(100), nullable=True)
    value: Mapped[float | None] = mapped_column(Float)
    unit: Mapped[str | None] = mapped_column(String(50), nullable=True)
    sleep_phase: Mapped[str | None] = mapped_column(String(50), nullable=True)
    raw_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
