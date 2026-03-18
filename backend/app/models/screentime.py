from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..database.db import Base


class RawScreenTimeSession(Base):
    __tablename__ = "raw_screentime_sessions"
    __table_args__ = (
        Index("ix_raw_screentime_sessions_source_device_id", "source_device_id"),
        Index("ix_raw_screentime_sessions_bundle_id", "bundle_id"),
        Index("ix_raw_screentime_sessions_start_time_utc", "start_time_utc"),
        Index("ix_raw_screentime_sessions_end_time_utc", "end_time_utc"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_device_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    bundle_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    platform: Mapped[str | None] = mapped_column(String(100), nullable=True)
    start_time_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_time_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    duration_seconds: Mapped[float] = mapped_column(Float, nullable=False)
    raw_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)

    url_visits: Mapped[list["RawScreenTimeUrlVisit"]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
    )


class RawScreenTimeUrlVisit(Base):
    __tablename__ = "raw_screentime_url_visits"
    __table_args__ = (
        Index("ix_raw_screentime_url_visits_session_id", "session_id"),
        Index("ix_raw_screentime_url_visits_domain", "domain"),
        Index("ix_raw_screentime_url_visits_visit_time_utc", "visit_time_utc"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_id: Mapped[int] = mapped_column(
        ForeignKey("raw_screentime_sessions.id", ondelete="CASCADE"),
        nullable=False,
    )
    url: Mapped[str] = mapped_column(String(2048), nullable=False)
    domain: Mapped[str | None] = mapped_column(String(255), nullable=True)
    title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    visit_time_utc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    raw_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)

    session: Mapped[RawScreenTimeSession] = relationship(back_populates="url_visits")
