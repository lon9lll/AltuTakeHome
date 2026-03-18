from __future__ import annotations

import logging
from dataclasses import dataclass
from statistics import mean, pstdev

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ..models import DailyBodyMetric, DailyDigitalMetric, DailyValenceScore

logger = logging.getLogger(__name__)

MIN_BASELINE_DAYS = 7
MAX_BASELINE_DAYS = 30


@dataclass(frozen=True)
class MetricConfig:
    name: str
    weight: float
    higher_is_better: bool
    source: str
    field_name: str


METRIC_CONFIGS = (
    MetricConfig("Sleep Duration", 0.15, True, "body", "sleep_duration_minutes"),
    MetricConfig("Exercise Minutes", 0.12, True, "body", "exercise_minutes"),
    MetricConfig("Step Count", 0.11, True, "body", "step_count"),
    MetricConfig("Resting Heart Rate", 0.10, False, "body", "resting_heart_rate"),
    MetricConfig("Active Energy", 0.06, True, "body", "active_energy_kcal"),
    MetricConfig("Mid-Sleep Phone Use", 0.14, False, "digital", "mid_sleep_phone_use_minutes"),
    MetricConfig("Social Media Time", 0.14, False, "digital", "social_media_minutes_total"),
    MetricConfig("Wake-to-First-Screen", 0.09, True, "digital", "wake_to_first_screen_minutes"),
    MetricConfig("Doomscroll Sessions", 0.09, False, "digital", "doomscroll_sessions"),
)


def compute_valence_scores(
    session: Session,
    *,
    reset: bool = False,
) -> dict[str, object]:
    """Compute daily Valence Scores from daily body and digital metrics."""
    if reset:
        clear_valence_scores(session)

    body_rows = session.scalars(select(DailyBodyMetric).order_by(DailyBodyMetric.date)).all()
    digital_rows = session.scalars(select(DailyDigitalMetric).order_by(DailyDigitalMetric.date)).all()

    body_by_date = {row.date: row for row in body_rows}
    digital_by_date = {row.date: row for row in digital_rows}
    all_dates = sorted(set(body_by_date) | set(digital_by_date))

    metric_history: dict[str, list[float]] = {config.field_name: [] for config in METRIC_CONFIGS}
    score_rows: list[DailyValenceScore] = []

    for metric_date in all_dates:
        metric_values = _get_metric_values_for_date(
            metric_date,
            body_by_date.get(metric_date),
            digital_by_date.get(metric_date),
        )

        available_metric_results = []
        for config in METRIC_CONFIGS:
            today_value = metric_values.get(config.field_name)
            result = _compute_metric_result(config, today_value, metric_history[config.field_name])
            if result is not None:
                available_metric_results.append(result)

        if available_metric_results:
            total_available_weight = sum(result["weight"] for result in available_metric_results)
            weighted_sum = sum(
                result["weight"] * result["adjusted_z"] for result in available_metric_results
            ) / total_available_weight
            score_rows.append(
                DailyValenceScore(
                    date=metric_date,
                    valence_score=_clamp_score(50 + 10 * weighted_sum),
                    weighted_sum=round(weighted_sum, 4),
                    baseline_days_used=min(result["baseline_days_used"] for result in available_metric_results),
                )
            )

        for config in METRIC_CONFIGS:
            today_value = metric_values.get(config.field_name)
            if today_value is not None:
                metric_history[config.field_name].append(float(today_value))

    if score_rows:
        session.add_all(score_rows)
    session.commit()

    return {
        "inserted_count": len(score_rows),
        "example_rows": score_rows[:5],
    }


def clear_valence_scores(session: Session) -> None:
    """Clear daily valence scores for local reruns."""
    session.execute(delete(DailyValenceScore))
    session.commit()


def _get_metric_values_for_date(
    metric_date,
    body_row: DailyBodyMetric | None,
    digital_row: DailyDigitalMetric | None,
) -> dict[str, float | None]:
    values: dict[str, float | None] = {}

    for config in METRIC_CONFIGS:
        source_row = body_row if config.source == "body" else digital_row
        raw_value = getattr(source_row, config.field_name, None) if source_row is not None else None
        values[config.field_name] = float(raw_value) if raw_value is not None else None

    return values


def _compute_metric_result(
    config: MetricConfig,
    today_value: float | None,
    history: list[float],
) -> dict[str, float | int] | None:
    if today_value is None:
        return None

    baseline_values = history[-MAX_BASELINE_DAYS:]
    if len(baseline_values) < MIN_BASELINE_DAYS:
        return None

    baseline_mean = mean(baseline_values)
    baseline_std = pstdev(baseline_values)
    z_score = _compute_z_score(today_value, baseline_mean, baseline_std)
    adjusted_z = z_score if config.higher_is_better else -z_score

    return {
        "weight": config.weight,
        "adjusted_z": adjusted_z,
        "baseline_days_used": len(baseline_values),
    }


def _compute_z_score(today_value: float, baseline_mean: float, baseline_std: float) -> float:
    if baseline_std == 0:
        return 0.0
    return (today_value - baseline_mean) / baseline_std


def _clamp_score(score: float) -> float:
    return round(max(0.0, min(100.0, score)), 2)
