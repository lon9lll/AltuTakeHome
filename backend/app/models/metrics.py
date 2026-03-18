from datetime import date, datetime, time

from sqlalchemy import Boolean, Date, DateTime, Float, Index, Integer, String, Time
from sqlalchemy.orm import Mapped, mapped_column

from ..database.db import Base


class NormalizedAppUsageEvent(Base):
    __tablename__ = "normalized_app_usage_events"
    __table_args__ = (
        Index("ix_normalized_app_usage_events_start_time_utc", "start_time_utc"),
        Index("ix_normalized_app_usage_events_end_time_utc", "end_time_utc"),
        Index("ix_normalized_app_usage_events_app_name", "app_name"),
        Index("ix_normalized_app_usage_events_domain", "domain"),
        Index("ix_normalized_app_usage_events_is_social_media", "is_social_media"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    start_time_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_time_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    duration_seconds: Mapped[float] = mapped_column(Float, nullable=False)
    platform: Mapped[str | None] = mapped_column(String(100), nullable=True)
    source_type: Mapped[str] = mapped_column(String(100), nullable=False)
    raw_bundle_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    app_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    domain: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_social_media: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class DailyBodyMetric(Base):
    __tablename__ = "daily_body_metrics"

    date: Mapped[date] = mapped_column(Date, primary_key=True)
    sleep_start_time: Mapped[time | None] = mapped_column(Time, nullable=True)
    sleep_end_time: Mapped[time | None] = mapped_column(Time, nullable=True)
    sleep_duration_minutes: Mapped[float | None] = mapped_column(Float, nullable=True)
    step_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    active_energy_kcal: Mapped[float | None] = mapped_column(Float, nullable=True)
    exercise_minutes: Mapped[float | None] = mapped_column(Float, nullable=True)
    resting_heart_rate: Mapped[float | None] = mapped_column(Float, nullable=True)


class DailyDigitalMetric(Base):
    __tablename__ = "daily_digital_metrics"

    date: Mapped[date] = mapped_column(Date, primary_key=True)
    wake_to_first_screen_minutes: Mapped[float | None] = mapped_column(Float, nullable=True)
    mid_sleep_phone_use_minutes: Mapped[float | None] = mapped_column(Float, nullable=True)
    doomscroll_sessions: Mapped[int | None] = mapped_column(Integer, nullable=True)
    social_media_minutes_total: Mapped[float | None] = mapped_column(Float, nullable=True)


class DailySocialMediaBreakdown(Base):
    __tablename__ = "daily_social_media_breakdown"
    __table_args__ = (
        Index("ix_daily_social_media_breakdown_date", "date"),
        Index("ix_daily_social_media_breakdown_date_app_name", "date", "app_name"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    date: Mapped[date] = mapped_column(Date, nullable=False)
    app_name: Mapped[str] = mapped_column(String(255), nullable=False)
    minutes_used: Mapped[float] = mapped_column(Float, nullable=False)


class DailyValenceScore(Base):
    __tablename__ = "daily_valence_scores"

    date: Mapped[date] = mapped_column(Date, primary_key=True)
    valence_score: Mapped[float] = mapped_column(Float, nullable=False)
    weighted_sum: Mapped[float] = mapped_column(Float, nullable=False)
    baseline_days_used: Mapped[int] = mapped_column(Integer, nullable=False)
