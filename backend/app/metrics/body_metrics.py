from __future__ import annotations

import logging
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ..models import DailyBodyMetric, RawHealthKitEvent

logger = logging.getLogger(__name__)

SLEEP_EVENT_TYPE = "sleep_interval"
STEP_COUNT_EVENT_TYPE = "steps_sample"
ACTIVE_ENERGY_EVENT_TYPE = "active_energy_sample"
EXERCISE_MINUTES_EVENT_TYPE = "exercise_minutes"
RESTING_HR_EVENT_TYPE = "resting_hr_sample"

INCLUDED_SLEEP_PHASES = {"core", "deep", "rem"}
SLEEP_WINDOW_GAP = timedelta(minutes=30)


@dataclass
class SleepInterval:
    start_time_utc: datetime
    end_time_utc: datetime
    timezone_name: str
    sleep_phase: str | None


@dataclass
class SleepWindow:
    start_time_local: datetime
    end_time_local: datetime
    sleep_duration_minutes: float

    @property
    def local_date(self) -> date:
        return self.end_time_local.date()


def compute_body_metrics(
    session: Session,
    *,
    reset: bool = False,
) -> dict[str, object]:
    """Compute daily body metrics from raw HealthKit events."""
    if reset:
        clear_body_metrics(session)

    raw_events = session.scalars(
        select(RawHealthKitEvent).order_by(RawHealthKitEvent.start_time_utc, RawHealthKitEvent.id)
    ).all()

    sleep_windows_by_date = _build_sleep_windows_by_date(raw_events)
    daily_aggregates = _aggregate_daily_body_events(raw_events)

    all_dates = sorted(set(sleep_windows_by_date) | set(daily_aggregates))
    metrics_rows: list[DailyBodyMetric] = []

    for metric_date in all_dates:
        aggregate = daily_aggregates.get(metric_date, {})
        sleep_window = sleep_windows_by_date.get(metric_date)

        metrics_rows.append(
            DailyBodyMetric(
                date=metric_date,
                sleep_start_time=sleep_window.start_time_local.time() if sleep_window else None,
                sleep_end_time=sleep_window.end_time_local.time() if sleep_window else None,
                sleep_duration_minutes=(
                    round(sleep_window.sleep_duration_minutes, 2) if sleep_window else None
                ),
                step_count=aggregate.get("step_count"),
                active_energy_kcal=_round_or_none(aggregate.get("active_energy_kcal")),
                exercise_minutes=_round_or_none(aggregate.get("exercise_minutes")),
                resting_heart_rate=_round_or_none(aggregate.get("resting_heart_rate")),
            )
        )

    if metrics_rows:
        session.add_all(metrics_rows)
    session.commit()

    return {
        "inserted_count": len(metrics_rows),
        "example_rows": metrics_rows[:5],
    }


def clear_body_metrics(session: Session) -> None:
    """Clear existing daily body metrics for local reruns."""
    session.execute(delete(DailyBodyMetric))
    session.commit()


def _build_sleep_windows_by_date(raw_events: list[RawHealthKitEvent]) -> dict[date, SleepWindow]:
    intervals_by_timezone: dict[str, list[SleepInterval]] = defaultdict(list)

    for event in raw_events:
        interval = _to_sleep_interval(event)
        if interval is None:
            continue
        intervals_by_timezone[interval.timezone_name].append(interval)

    selected_windows: dict[date, SleepWindow] = {}

    for timezone_name, intervals in intervals_by_timezone.items():
        intervals.sort(key=lambda item: item.start_time_utc)
        for window in _group_sleep_windows(intervals, timezone_name):
            existing = selected_windows.get(window.local_date)
            if existing is None or window.sleep_duration_minutes > existing.sleep_duration_minutes:
                selected_windows[window.local_date] = window

    return selected_windows


def _group_sleep_windows(intervals: list[SleepInterval], timezone_name: str) -> list[SleepWindow]:
    tzinfo = _get_tzinfo(timezone_name)
    windows: list[SleepWindow] = []

    current_start: datetime | None = None
    current_end: datetime | None = None
    current_duration_minutes = 0.0

    for interval in intervals:
        if current_start is None or current_end is None:
            current_start = interval.start_time_utc
            current_end = interval.end_time_utc
            current_duration_minutes = _sleep_duration_minutes(interval)
            continue

        gap = interval.start_time_utc - current_end
        if gap <= SLEEP_WINDOW_GAP:
            current_end = max(current_end, interval.end_time_utc)
            current_duration_minutes += _sleep_duration_minutes(interval)
            continue

        windows.append(
            SleepWindow(
                start_time_local=current_start.astimezone(tzinfo),
                end_time_local=current_end.astimezone(tzinfo),
                sleep_duration_minutes=current_duration_minutes,
            )
        )
        current_start = interval.start_time_utc
        current_end = interval.end_time_utc
        current_duration_minutes = _sleep_duration_minutes(interval)

    if current_start is not None and current_end is not None:
        windows.append(
            SleepWindow(
                start_time_local=current_start.astimezone(tzinfo),
                end_time_local=current_end.astimezone(tzinfo),
                sleep_duration_minutes=current_duration_minutes,
            )
        )

    return windows


def _aggregate_daily_body_events(
    raw_events: list[RawHealthKitEvent],
) -> dict[date, dict[str, int | float | None]]:
    daily_metrics: dict[date, dict[str, int | float | None]] = defaultdict(
        lambda: {
            "step_count": 0,
            "step_count_seen": 0,
            "active_energy_kcal": 0.0,
            "active_energy_seen": 0,
            "exercise_minutes": 0.0,
            "exercise_minutes_seen": 0,
            "resting_heart_rate_sum": 0.0,
            "resting_heart_rate_count": 0,
        }
    )

    for event in raw_events:
        if event.start_time_utc is None:
            logger.warning("Skipping HealthKit event %s: missing start_time_utc.", event.id)
            continue

        local_date = _to_local_datetime(event.start_time_utc, event.timezone).date()
        value = event.value

        if event.event_type == STEP_COUNT_EVENT_TYPE:
            if value is None:
                logger.warning("Skipping step_count event %s: missing value.", event.id)
                continue
            daily_metrics[local_date]["step_count"] += int(round(value))
            daily_metrics[local_date]["step_count_seen"] += 1
        elif event.event_type == ACTIVE_ENERGY_EVENT_TYPE:
            if value is None:
                logger.warning("Skipping active_energy event %s: missing value.", event.id)
                continue
            daily_metrics[local_date]["active_energy_kcal"] += float(value)
            daily_metrics[local_date]["active_energy_seen"] += 1
        elif event.event_type == EXERCISE_MINUTES_EVENT_TYPE:
            if value is None:
                logger.warning("Skipping exercise_minutes event %s: missing value.", event.id)
                continue
            daily_metrics[local_date]["exercise_minutes"] += float(value)
            daily_metrics[local_date]["exercise_minutes_seen"] += 1
        elif event.event_type == RESTING_HR_EVENT_TYPE:
            if value is None:
                logger.warning("Skipping resting_hr_sample event %s: missing value.", event.id)
                continue
            daily_metrics[local_date]["resting_heart_rate_sum"] += float(value)
            daily_metrics[local_date]["resting_heart_rate_count"] += 1

    finalized: dict[date, dict[str, int | float | None]] = {}
    for metric_date, values in daily_metrics.items():
        resting_count = int(values["resting_heart_rate_count"])
        finalized[metric_date] = {
            "step_count": int(values["step_count"]) if values["step_count_seen"] else None,
            "active_energy_kcal": (
                float(values["active_energy_kcal"]) if values["active_energy_seen"] else None
            ),
            "exercise_minutes": (
                float(values["exercise_minutes"]) if values["exercise_minutes_seen"] else None
            ),
            "resting_heart_rate": (
                float(values["resting_heart_rate_sum"]) / resting_count if resting_count else None
            ),
        }

    return finalized


def _to_sleep_interval(event: RawHealthKitEvent) -> SleepInterval | None:
    if event.event_type != SLEEP_EVENT_TYPE:
        return None

    if event.start_time_utc is None or event.end_time_utc is None:
        logger.warning("Skipping sleep event %s: missing start or end time.", event.id)
        return None

    if event.end_time_utc <= event.start_time_utc:
        logger.warning("Skipping sleep event %s: end time is not after start time.", event.id)
        return None

    return SleepInterval(
        start_time_utc=event.start_time_utc,
        end_time_utc=event.end_time_utc,
        timezone_name=event.timezone or "UTC",
        sleep_phase=(event.sleep_phase or "").lower() or None,
    )


def _sleep_duration_minutes(interval: SleepInterval) -> float:
    if interval.sleep_phase not in INCLUDED_SLEEP_PHASES:
        return 0.0
    return (interval.end_time_utc - interval.start_time_utc).total_seconds() / 60.0


def _to_local_datetime(timestamp_utc: datetime, timezone_name: str | None) -> datetime:
    return timestamp_utc.astimezone(_get_tzinfo(timezone_name or "UTC"))


def _get_tzinfo(timezone_name: str) -> ZoneInfo:
    try:
        return ZoneInfo(timezone_name)
    except ZoneInfoNotFoundError:
        logger.warning("Unknown timezone '%s'; falling back to UTC.", timezone_name)
        return ZoneInfo("UTC")


def _round_or_none(value: float | None) -> float | None:
    if value is None:
        return None
    return round(value, 2)
