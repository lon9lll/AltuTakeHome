from __future__ import annotations

import json
import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from ..models import RawScreenTimeSession, RawScreenTimeUrlVisit

logger = logging.getLogger(__name__)


def load_screentime_payload(path: str | Path) -> dict[str, Any]:
    """Load the Screen Time export JSON object from disk."""
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("Screen Time input must be a JSON object with sessions.")
    return payload


def parse_screentime_sessions(
    payload: dict[str, Any],
) -> tuple[list[RawScreenTimeSession], int, int]:
    """Convert Screen Time payload into ORM models."""
    sessions_payload = payload.get("sessions", [])
    if not isinstance(sessions_payload, list):
        raise ValueError("Screen Time payload must contain a 'sessions' array.")

    parsed_sessions: list[RawScreenTimeSession] = []
    skipped_sessions = 0
    skipped_url_visits = 0

    for index, raw_session in enumerate(sessions_payload):
        model, skipped_urls_for_session = parse_screentime_session(raw_session, index=index)
        skipped_url_visits += skipped_urls_for_session

        if model is None:
            skipped_sessions += 1
            continue

        parsed_sessions.append(model)

    return parsed_sessions, skipped_sessions, skipped_url_visits


def parse_screentime_session(
    raw_session: dict[str, Any],
    *,
    index: int,
) -> tuple[RawScreenTimeSession | None, int]:
    """Parse a single Screen Time session and any nested URL visits."""
    if not isinstance(raw_session, dict):
        logger.warning("Skipping Screen Time session at index %s: expected an object.", index)
        return None, 0

    start_time = _parse_utc_datetime(raw_session.get("startTime"))
    end_time = _parse_utc_datetime(raw_session.get("endTime"))
    duration_seconds = _as_float(raw_session.get("durationSeconds"))

    if start_time is None or end_time is None:
        logger.warning(
            "Skipping Screen Time session at index %s: invalid startTime or endTime.",
            index,
        )
        return None, 0

    if duration_seconds is None:
        logger.warning(
            "Skipping Screen Time session at index %s: invalid durationSeconds.",
            index,
        )
        return None, 0

    url_models: list[RawScreenTimeUrlVisit] = []
    skipped_url_visits = 0
    raw_urls = raw_session.get("urls")

    if raw_urls is None:
        raw_urls = []
    elif not isinstance(raw_urls, list):
        logger.warning(
            "Ignoring malformed urls for Screen Time session at index %s: expected a list.",
            index,
        )
        raw_urls = []

    for url_index, raw_url_visit in enumerate(raw_urls):
        url_model = parse_url_visit(raw_url_visit, session_index=index, url_index=url_index)
        if url_model is None:
            skipped_url_visits += 1
            continue
        url_models.append(url_model)

    session_model = RawScreenTimeSession(
        source_device_id=_as_string(raw_session.get("sourceDeviceID")),
        bundle_id=_as_string(raw_session.get("bundleId")),
        platform=_as_string(raw_session.get("platform")),
        start_time_utc=start_time,
        end_time_utc=end_time,
        duration_seconds=duration_seconds,
        raw_json=raw_session,
        url_visits=url_models,
    )

    return session_model, skipped_url_visits


def parse_url_visit(
    raw_url_visit: dict[str, Any],
    *,
    session_index: int,
    url_index: int,
) -> RawScreenTimeUrlVisit | None:
    if not isinstance(raw_url_visit, dict):
        logger.warning(
            "Skipping URL visit %s for Screen Time session %s: expected an object.",
            url_index,
            session_index,
        )
        return None

    url = _as_string(raw_url_visit.get("url"))
    if not url:
        logger.warning(
            "Skipping URL visit %s for Screen Time session %s: missing url.",
            url_index,
            session_index,
        )
        return None

    return RawScreenTimeUrlVisit(
        url=url,
        domain=_extract_domain(url),
        title=_as_string(raw_url_visit.get("title")),
        visit_time_utc=_parse_utc_datetime(raw_url_visit.get("visitTime")),
        duration_seconds=_as_float(raw_url_visit.get("durationSeconds")),
        raw_json=raw_url_visit,
    )


def _extract_domain(url: str) -> str | None:
    try:
        parsed = urlparse(url)
    except ValueError:
        return None

    domain = parsed.netloc.lower().strip()
    if domain.startswith("www."):
        domain = domain[4:]

    return domain or None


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
