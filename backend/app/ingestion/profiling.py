from __future__ import annotations

from collections import Counter
from typing import Any
from urllib.parse import urlparse


def profile_healthkit_payload(payload: list[dict[str, Any]]) -> dict[str, Any]:
    event_types = Counter()
    sleep_phases: set[str] = set()

    for event in payload:
        if not isinstance(event, dict):
            continue

        event_type = event.get("eventType")
        if isinstance(event_type, str) and event_type:
            event_types[event_type] += 1

        dimensions = event.get("dimensions")
        if isinstance(dimensions, dict):
            sleep_phase = dimensions.get("sleep_phase")
            if isinstance(sleep_phase, str) and sleep_phase:
                sleep_phases.add(sleep_phase)

    return {
        "distinct_event_types": sorted(event_types.keys()),
        "counts_by_event_type": dict(sorted(event_types.items())),
        "distinct_sleep_phases": sorted(sleep_phases),
    }


def profile_screentime_payload(payload: dict[str, Any]) -> dict[str, Any]:
    bundle_ids = Counter()
    domains: set[str] = set()

    sessions = payload.get("sessions", [])
    if not isinstance(sessions, list):
        sessions = []

    for session in sessions:
        if not isinstance(session, dict):
            continue

        bundle_id = session.get("bundleId")
        if isinstance(bundle_id, str) and bundle_id:
            bundle_ids[bundle_id] += 1

        raw_urls = session.get("urls")
        if not isinstance(raw_urls, list):
            continue

        for url_visit in raw_urls:
            if not isinstance(url_visit, dict):
                continue
            url = url_visit.get("url")
            if not isinstance(url, str) or not url:
                continue
            domain = _extract_domain(url)
            if domain:
                domains.add(domain)

    return {
        "distinct_bundle_ids": sorted(bundle_ids.keys()),
        "counts_by_bundle_id": dict(sorted(bundle_ids.items())),
        "distinct_browser_domains": sorted(domains),
    }


def format_profile_summary(title: str, summary: dict[str, Any]) -> str:
    lines = [title]
    for key, value in summary.items():
        lines.append(f"- {key}: {value}")
    return "\n".join(lines)


def _extract_domain(url: str) -> str | None:
    try:
        parsed = urlparse(url)
    except ValueError:
        return None

    domain = parsed.netloc.lower().strip()
    if domain.startswith("www."):
        domain = domain[4:]
    return domain or None
