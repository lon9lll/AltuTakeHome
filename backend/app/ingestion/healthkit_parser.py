from __future__ import annotations

import json
import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ..models import RawHealthKitEvent

logger = logging.getLogger(__name__)


def load_healthkit_payload(path: str | Path) -> list[dict[str, Any]]:
    """Load the HealthKit export JSON array from disk."""
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(payload, list):
        raise ValueError("HealthKit input must be a JSON array of events.")
    return payload


def parse_healthkit_events(
    payload: list[dict[str, Any]],
) -> tuple[list[RawHealthKitEvent], int]:
    """Convert raw HealthKit payloads into ORM models."""
    parsed_events: list[RawHealthKitEvent] = []
    skipped_records = 0
    seen_source_event_ids: set[str] = set()

    for index, raw_event in enumerate(payload):
        model = parse_healthkit_event(raw_event, index=index)
        if model is None:
            skipped_records += 1
            continue

        if model.source_event_id and model.source_event_id in seen_source_event_ids:
            logger.warning(
                "Skipping duplicate HealthKit sourceEventId '%s' at index %s.",
                model.source_event_id,
                index,
            )
            skipped_records += 1
            continue

        if model.source_event_id:
            seen_source_event_ids.add(model.source_event_id)

        parsed_events.append(model)

    return parsed_events, skipped_records


def parse_healthkit_event(
    raw_event: dict[str, Any],
    *,
    index: int,
) -> RawHealthKitEvent | None:
    """Parse a single HealthKit event with defensive validation."""
    if not isinstance(raw_event, dict):
        logger.warning("Skipping HealthKit record at index %s: expected an object.", index)
        return None

    event_type = _as_string(raw_event.get("eventType"))
    start_time = _parse_utc_datetime(raw_event.get("startTime"))

    if not event_type:
        logger.warning("Skipping HealthKit record at index %s: missing eventType.", index)
        return None

    if start_time is None:
        logger.warning("Skipping HealthKit record at index %s: invalid startTime.", index)
        return None

    dimensions = raw_event.get("dimensions")
    sleep_phase = None
    if isinstance(dimensions, dict):
        sleep_phase = _as_string(dimensions.get("sleep_phase"))

    value = _as_float(raw_event.get("value"))

    return RawHealthKitEvent(
        source_event_id=_as_string(raw_event.get("sourceEventId")),
        event_type=event_type,
        start_time_utc=start_time,
        end_time_utc=_parse_utc_datetime(raw_event.get("endTime")),
        timezone=_as_string(raw_event.get("timezone")),
        value=value,
        unit=_as_string(raw_event.get("unit")),
        sleep_phase=sleep_phase,
        raw_json=raw_event,
    )


def _parse_utc_datetime(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if not isinstance(value, str):
        return None

    normalized = value.replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError:
        return None

    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)

    return parsed.astimezone(UTC)


def _as_float(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _as_string(value: Any) -> str | None:
    if value in (None, ""):
        return None
    if isinstance(value, str):
        return value
    return str(value)
