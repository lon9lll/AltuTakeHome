from __future__ import annotations

import logging
from datetime import datetime, timedelta
from collections import Counter
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, selectinload

from ..models import NormalizedAppUsageEvent, RawScreenTimeSession, RawScreenTimeUrlVisit
from .app_mapper import (
    is_browser_bundle_id,
    is_social_media_app,
    map_bundle_id_to_app_name,
    map_domain_to_app_name,
    normalize_domain,
)

logger = logging.getLogger(__name__)


def normalize_screentime_usage(
    session: Session,
    *,
    reset: bool = False,
) -> dict[str, Any]:
    """Normalize raw Screen Time rows into unified app usage events."""
    if reset:
        clear_normalized_usage(session)

    raw_sessions = session.scalars(
        select(RawScreenTimeSession).options(selectinload(RawScreenTimeSession.url_visits))
    ).all()

    normalized_events: list[NormalizedAppUsageEvent] = []
    skipped_sessions = 0
    skipped_url_visits = 0
    inserted_counts = Counter()

    for raw_session in raw_sessions:
        session_events, skipped_for_session, skipped_urls_for_session = normalize_session(raw_session)
        skipped_sessions += skipped_for_session
        skipped_url_visits += skipped_urls_for_session

        for event in session_events:
            normalized_events.append(event)
            inserted_counts[(event.source_type, event.app_name or "Unknown")] += 1

    if normalized_events:
        session.add_all(normalized_events)
    session.commit()

    return {
        "inserted_total": len(normalized_events),
        "skipped_sessions": skipped_sessions,
        "skipped_url_visits": skipped_url_visits,
        "counts_by_source_type_and_app_name": dict(sorted(inserted_counts.items())),
    }


def clear_normalized_usage(session: Session) -> None:
    """Clear normalized usage rows for local reruns."""
    session.execute(delete(NormalizedAppUsageEvent))
    session.commit()


def normalize_session(
    raw_session: RawScreenTimeSession,
) -> tuple[list[NormalizedAppUsageEvent], int, int]:
    """Normalize one raw Screen Time session."""
    if (
        raw_session.start_time_utc is None
        or raw_session.end_time_utc is None
        or raw_session.duration_seconds is None
        or raw_session.duration_seconds < 0
    ):
        logger.warning("Skipping Screen Time session %s due to malformed timestamps or duration.", raw_session.id)
        return [], 1, 0

    bundle_id = raw_session.bundle_id
    if is_browser_bundle_id(bundle_id) and raw_session.url_visits:
        browser_events, skipped_browser_visits = normalize_browser_session(raw_session)
        return browser_events, 0, skipped_browser_visits

    app_name = map_bundle_id_to_app_name(bundle_id)
    event = NormalizedAppUsageEvent(
        start_time_utc=raw_session.start_time_utc,
        end_time_utc=raw_session.end_time_utc,
        duration_seconds=float(raw_session.duration_seconds),
        platform=raw_session.platform,
        source_type="native_app",
        raw_bundle_id=bundle_id,
        app_name=app_name,
        domain=None,
        is_social_media=is_social_media_app(app_name),
    )
    return [event], 0, 0


def normalize_browser_session(
    raw_session: RawScreenTimeSession,
) -> tuple[list[NormalizedAppUsageEvent], int]:
    """Normalize browser session URL visits into app usage events."""
    normalized_events: list[NormalizedAppUsageEvent] = []
    skipped_url_visits = 0

    for url_visit in raw_session.url_visits:
        event = normalize_url_visit(raw_session, url_visit)
        if event is None:
            logger.warning(
                "Skipping URL visit %s for raw Screen Time session %s due to malformed data.",
                url_visit.id,
                raw_session.id,
            )
            skipped_url_visits += 1
            continue
        normalized_events.append(event)

    return normalized_events, skipped_url_visits


def normalize_url_visit(
    raw_session: RawScreenTimeSession,
    url_visit: RawScreenTimeUrlVisit,
) -> NormalizedAppUsageEvent | None:
    if url_visit.visit_time_utc is None or url_visit.duration_seconds is None or url_visit.duration_seconds < 0:
        return None

    domain = normalize_domain(url_visit.domain)
    app_name = map_domain_to_app_name(domain)

    return NormalizedAppUsageEvent(
        start_time_utc=url_visit.visit_time_utc,
        end_time_utc=_calculate_end_time(url_visit),
        duration_seconds=float(url_visit.duration_seconds),
        platform=raw_session.platform,
        source_type="browser_url",
        raw_bundle_id=raw_session.bundle_id,
        app_name=app_name or domain or map_bundle_id_to_app_name(raw_session.bundle_id),
        domain=domain,
        is_social_media=is_social_media_app(app_name),
    )


def _calculate_end_time(url_visit: RawScreenTimeUrlVisit) -> datetime:
    return url_visit.visit_time_utc + _seconds_to_timedelta(url_visit.duration_seconds)


def _seconds_to_timedelta(duration_seconds: float) -> timedelta:
    return timedelta(seconds=float(duration_seconds))
