from __future__ import annotations

import logging
import os
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ..models import (
    DailyBodyMetric,
    DailyDigitalMetric,
    DailySocialMediaBreakdown,
    NormalizedAppUsageEvent,
)

logger = logging.getLogger(__name__)

DOOMSCROLL_GAP = timedelta(seconds=30)
DOOMSCROLL_THRESHOLD = timedelta(minutes=10)


@dataclass
class LocalUsageEvent:
    start_local: datetime
    end_local: datetime
    app_name: str | None
    is_social_media: bool


@dataclass
class SleepWindow:
    start_local: datetime
    end_local: datetime


def compute_digital_metrics(
    session: Session,
    *,
    reset: bool = False,
    timezone_name: str | None = None,
) -> dict[str, object]:
    """Compute daily digital metrics from normalized usage and daily body metrics."""
    if reset:
        clear_digital_metrics(session)

    local_tz = _resolve_local_timezone(timezone_name)
    body_rows = session.scalars(select(DailyBodyMetric).order_by(DailyBodyMetric.date)).all()
    raw_usage_events = session.scalars(
        select(NormalizedAppUsageEvent).order_by(
            NormalizedAppUsageEvent.start_time_utc,
            NormalizedAppUsageEvent.id,
        )
    ).all()

    usage_events, skipped_usage_events = _build_local_usage_events(raw_usage_events, local_tz)
    sleep_windows = _build_sleep_windows(body_rows, local_tz)
    wake_to_first_screen = _compute_wake_to_first_screen(sleep_windows, usage_events)
    mid_sleep_phone_use = _compute_mid_sleep_phone_use(sleep_windows, usage_events)
    social_breakdown = _compute_social_media_breakdown(usage_events)
    doomscroll_counts = _compute_doomscroll_sessions(usage_events)

    all_dates = sorted(
        set(sleep_windows)
        | {row.date for row in body_rows}
        | set(social_breakdown)
        | set(doomscroll_counts)
    )

    digital_rows: list[DailyDigitalMetric] = []
    breakdown_rows: list[DailySocialMediaBreakdown] = []

    for metric_date in all_dates:
        daily_breakdown = social_breakdown.get(metric_date, {})
        total_social_minutes = sum(daily_breakdown.values())

        digital_rows.append(
            DailyDigitalMetric(
                date=metric_date,
                wake_to_first_screen_minutes=_round_or_none(wake_to_first_screen.get(metric_date)),
                mid_sleep_phone_use_minutes=_round_or_none(mid_sleep_phone_use.get(metric_date)),
                doomscroll_sessions=doomscroll_counts.get(metric_date, 0),
                social_media_minutes_total=round(total_social_minutes, 2),
            )
        )

        for app_name, minutes_used in sorted(daily_breakdown.items()):
            breakdown_rows.append(
                DailySocialMediaBreakdown(
                    date=metric_date,
                    app_name=app_name,
                    minutes_used=round(minutes_used, 2),
                )
            )

    if digital_rows:
        session.add_all(digital_rows)
    if breakdown_rows:
        session.add_all(breakdown_rows)
    session.commit()

    return {
        "inserted_digital_rows": len(digital_rows),
        "inserted_breakdown_rows": len(breakdown_rows),
        "skipped_usage_events": skipped_usage_events,
        "example_digital_rows": digital_rows[:5],
        "example_breakdown_rows": breakdown_rows[:5],
        "timezone_name": getattr(local_tz, "key", str(local_tz)),
    }


def clear_digital_metrics(session: Session) -> None:
    """Clear digital metric tables for local reruns."""
    session.execute(delete(DailySocialMediaBreakdown))
    session.execute(delete(DailyDigitalMetric))
    session.commit()


def _build_local_usage_events(
    raw_usage_events: list[NormalizedAppUsageEvent],
    local_tz: ZoneInfo,
) -> tuple[list[LocalUsageEvent], int]:
    local_events: list[LocalUsageEvent] = []
    skipped = 0

    for event in raw_usage_events:
        if event.start_time_utc is None or event.end_time_utc is None:
            logger.warning("Skipping normalized usage event %s: missing timestamps.", event.id)
            skipped += 1
            continue

        if event.end_time_utc <= event.start_time_utc:
            logger.warning("Skipping normalized usage event %s: end before start.", event.id)
            skipped += 1
            continue

        local_events.append(
            LocalUsageEvent(
                start_local=event.start_time_utc.astimezone(local_tz),
                end_local=event.end_time_utc.astimezone(local_tz),
                app_name=event.app_name,
                is_social_media=bool(event.is_social_media),
            )
        )

    local_events.sort(key=lambda item: item.start_local)
    return local_events, skipped


def _build_sleep_windows(
    body_rows: list[DailyBodyMetric],
    local_tz: ZoneInfo,
) -> dict[date, SleepWindow]:
    windows: dict[date, SleepWindow] = {}

    for row in body_rows:
        if row.sleep_start_time is None or row.sleep_end_time is None:
            continue

        end_local = datetime.combine(row.date, row.sleep_end_time, tzinfo=local_tz)
        start_date = row.date
        if row.sleep_start_time > row.sleep_end_time:
            start_date = row.date - timedelta(days=1)

        start_local = datetime.combine(start_date, row.sleep_start_time, tzinfo=local_tz)
        if end_local <= start_local:
            logger.warning("Skipping malformed sleep window for %s.", row.date)
            continue

        windows[row.date] = SleepWindow(start_local=start_local, end_local=end_local)

    return windows


def _compute_wake_to_first_screen(
    sleep_windows: dict[date, SleepWindow],
    usage_events: list[LocalUsageEvent],
) -> dict[date, float | None]:
    first_start_by_date: dict[date, list[datetime]] = defaultdict(list)

    for event in usage_events:
        first_start_by_date[event.start_local.date()].append(event.start_local)

    wake_to_first_screen: dict[date, float | None] = {}
    for metric_date, window in sleep_windows.items():
        first_event_start = next(
            (start for start in first_start_by_date.get(metric_date, []) if start >= window.end_local),
            None,
        )
        if first_event_start is None:
            wake_to_first_screen[metric_date] = None
            continue

        wake_to_first_screen[metric_date] = (
            first_event_start - window.end_local
        ).total_seconds() / 60.0

    return wake_to_first_screen


def _compute_mid_sleep_phone_use(
    sleep_windows: dict[date, SleepWindow],
    usage_events: list[LocalUsageEvent],
) -> dict[date, float | None]:
    mid_sleep_phone_use: dict[date, float | None] = {}

    for metric_date, window in sleep_windows.items():
        overlap_minutes = 0.0
        for event in usage_events:
            overlap_minutes += _overlap_minutes(
                window.start_local,
                window.end_local,
                event.start_local,
                event.end_local,
            )
        mid_sleep_phone_use[metric_date] = round(overlap_minutes, 2)

    return mid_sleep_phone_use


def _compute_social_media_breakdown(
    usage_events: list[LocalUsageEvent],
) -> dict[date, dict[str, float]]:
    breakdown: dict[date, dict[str, float]] = defaultdict(lambda: defaultdict(float))

    for event in usage_events:
        if not event.is_social_media:
            continue

        app_name = event.app_name
        if not app_name:
            logger.warning("Skipping social media usage event with missing app_name.")
            continue

        for segment_date, segment_start, segment_end in _split_by_local_day(
            event.start_local,
            event.end_local,
        ):
            breakdown[segment_date][app_name] += (
                segment_end - segment_start
            ).total_seconds() / 60.0

    return {metric_date: dict(apps) for metric_date, apps in breakdown.items()}


def _compute_doomscroll_sessions(usage_events: list[LocalUsageEvent]) -> dict[date, int]:
    segments_by_date: dict[date, list[tuple[datetime, datetime]]] = defaultdict(list)

    for event in usage_events:
        if not event.is_social_media:
            continue

        for segment_date, segment_start, segment_end in _split_by_local_day(
            event.start_local,
            event.end_local,
        ):
            segments_by_date[segment_date].append((segment_start, segment_end))

    doomscroll_counts: dict[date, int] = {}
    for metric_date, intervals in segments_by_date.items():
        merged = _merge_intervals(intervals, max_gap=DOOMSCROLL_GAP)
        doomscroll_counts[metric_date] = sum(
            1
            for start_local, end_local in merged
            if end_local - start_local > DOOMSCROLL_THRESHOLD
        )

    return doomscroll_counts


def _split_by_local_day(
    start_local: datetime,
    end_local: datetime,
) -> list[tuple[date, datetime, datetime]]:
    if end_local <= start_local:
        return []

    segments: list[tuple[date, datetime, datetime]] = []
    cursor = start_local

    while cursor.date() < end_local.date():
        next_midnight = datetime.combine(
            cursor.date() + timedelta(days=1),
            time.min,
            tzinfo=cursor.tzinfo,
        )
        segments.append((cursor.date(), cursor, next_midnight))
        cursor = next_midnight

    segments.append((cursor.date(), cursor, end_local))
    return segments


def _merge_intervals(
    intervals: list[tuple[datetime, datetime]],
    *,
    max_gap: timedelta,
) -> list[tuple[datetime, datetime]]:
    if not intervals:
        return []

    sorted_intervals = sorted(intervals, key=lambda interval: interval[0])
    merged: list[tuple[datetime, datetime]] = []
    current_start, current_end = sorted_intervals[0]

    for start_local, end_local in sorted_intervals[1:]:
        if start_local <= current_end + max_gap:
            current_end = max(current_end, end_local)
            continue

        merged.append((current_start, current_end))
        current_start, current_end = start_local, end_local

    merged.append((current_start, current_end))
    return merged


def _overlap_minutes(
    first_start: datetime,
    first_end: datetime,
    second_start: datetime,
    second_end: datetime,
) -> float:
    overlap_start = max(first_start, second_start)
    overlap_end = min(first_end, second_end)
    if overlap_end <= overlap_start:
        return 0.0

    return (overlap_end - overlap_start).total_seconds() / 60.0


def _resolve_local_timezone(timezone_name: str | None) -> ZoneInfo:
    candidates = [
        timezone_name,
        os.getenv("LOCAL_TIMEZONE"),
        os.getenv("TZ"),
        getattr(datetime.now().astimezone().tzinfo, "key", None),
    ]

    for candidate in candidates:
        if not candidate:
            continue
        try:
            return ZoneInfo(candidate)
        except ZoneInfoNotFoundError:
            logger.warning("Unknown timezone '%s'; trying next fallback.", candidate)

    return ZoneInfo("UTC")


def _round_or_none(value: float | None) -> float | None:
    if value is None:
        return None
    return round(value, 2)
