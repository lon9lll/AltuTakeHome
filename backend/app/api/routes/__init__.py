from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ...database.db import get_db
from ...models import (
    DailyBodyMetric,
    DailyDigitalMetric,
    DailySocialMediaBreakdown,
    DailyValenceScore,
)

api_router = APIRouter()


@api_router.get("/health")
def healthcheck() -> dict[str, str]:
    return {"status": "ok"}


@api_router.get("/valence/trend")
def get_valence_trend(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    rows = db.scalars(
        select(DailyValenceScore).order_by(DailyValenceScore.date.asc())
    ).all()
    return [
        {
            "date": row.date,
            "valence_score": row.valence_score,
        }
        for row in rows
    ]


@api_router.get("/metrics/body")
def get_body_metrics(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    rows = db.scalars(
        select(DailyBodyMetric).order_by(DailyBodyMetric.date.asc())
    ).all()
    return [
        {
            "date": row.date,
            "sleep_start_time": row.sleep_start_time,
            "sleep_end_time": row.sleep_end_time,
            "sleep_duration_minutes": row.sleep_duration_minutes,
            "step_count": row.step_count,
            "active_energy_kcal": row.active_energy_kcal,
            "exercise_minutes": row.exercise_minutes,
            "resting_heart_rate": row.resting_heart_rate,
        }
        for row in rows
    ]


@api_router.get("/metrics/digital")
def get_digital_metrics(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    rows = db.scalars(
        select(DailyDigitalMetric).order_by(DailyDigitalMetric.date.asc())
    ).all()
    return [
        {
            "date": row.date,
            "wake_to_first_screen_minutes": row.wake_to_first_screen_minutes,
            "mid_sleep_phone_use_minutes": row.mid_sleep_phone_use_minutes,
            "doomscroll_sessions": row.doomscroll_sessions,
            "social_media_minutes_total": row.social_media_minutes_total,
        }
        for row in rows
    ]


@api_router.get("/metrics/social-breakdown")
def get_social_breakdown(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    rows = db.scalars(
        select(DailySocialMediaBreakdown).order_by(
            DailySocialMediaBreakdown.date.asc(),
            DailySocialMediaBreakdown.app_name.asc(),
        )
    ).all()
    return [
        {
            "date": row.date,
            "app_name": row.app_name,
            "minutes_used": row.minutes_used,
        }
        for row in rows
    ]


@api_router.get("/dashboard/summary")
def get_dashboard_summary(db: Session = Depends(get_db)) -> dict[str, Any]:
    latest_valence_score = db.scalar(
        select(DailyValenceScore.valence_score)
        .order_by(DailyValenceScore.date.desc())
        .limit(1)
    )
    latest_resting_hr = db.scalar(
        select(DailyBodyMetric.resting_heart_rate)
        .where(DailyBodyMetric.resting_heart_rate.is_not(None))
        .order_by(DailyBodyMetric.date.desc())
        .limit(1)
    )
    average_daily_steps = db.scalar(select(func.avg(DailyBodyMetric.step_count)))
    average_social_media_minutes = db.scalar(
        select(func.avg(DailyDigitalMetric.social_media_minutes_total))
    )
    total_doomscroll_sessions = db.scalar(select(func.sum(DailyDigitalMetric.doomscroll_sessions)))
    average_wake_to_screen_minutes = db.scalar(
        select(func.avg(DailyDigitalMetric.wake_to_first_screen_minutes))
    )
    average_sleep_duration_minutes = db.scalar(
        select(func.avg(DailyBodyMetric.sleep_duration_minutes))
    )

    return {
        "latest_valence_score": _round_or_none(latest_valence_score),
        "latest_resting_hr": _round_or_none(latest_resting_hr),
        "average_daily_steps": _round_or_none(average_daily_steps),
        "average_social_media_minutes": _round_or_none(average_social_media_minutes),
        "total_doomscroll_sessions": int(total_doomscroll_sessions)
        if total_doomscroll_sessions is not None
        else None,
        "average_wake_to_screen_minutes": _round_or_none(average_wake_to_screen_minutes),
        "average_sleep_duration_minutes": _round_or_none(average_sleep_duration_minutes),
    }


def _round_or_none(value: Any) -> float | None:
    if value is None:
        return None
    return round(float(value), 2)
