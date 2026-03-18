from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_ROOT = PROJECT_ROOT / "backend"

if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from sqlalchemy import delete
from sqlalchemy.exc import SQLAlchemyError

from app.database.db import SessionLocal
from app.ingestion.healthkit_parser import load_healthkit_payload, parse_healthkit_events
from app.ingestion.profiling import (
    format_profile_summary,
    profile_healthkit_payload,
    profile_screentime_payload,
)
from app.ingestion.screentime_parser import load_screentime_payload, parse_screentime_sessions
from app.models import RawHealthKitEvent, RawScreenTimeSession, RawScreenTimeUrlVisit

logger = logging.getLogger(__name__)


def main() -> int:
    args = parse_args()
    configure_logging()

    healthkit_path = resolve_data_path(args.healthkit_path, "healthkit_export.json")
    screentime_path = resolve_data_path(args.screentime_path, "screentime_log.json")

    try:
        healthkit_payload = load_healthkit_payload(healthkit_path)
        screentime_payload = load_screentime_payload(screentime_path)
    except (OSError, ValueError) as exc:
        logger.error("Failed to load input data: %s", exc)
        return 1

    if args.profile:
        print(format_profile_summary("HealthKit profile", profile_healthkit_payload(healthkit_payload)))
        print()
        print(format_profile_summary("Screen Time profile", profile_screentime_payload(screentime_payload)))
        print()

    healthkit_models, skipped_healthkit = parse_healthkit_events(healthkit_payload)
    screentime_models, skipped_sessions, skipped_url_visits = parse_screentime_sessions(
        screentime_payload
    )

    try:
        with SessionLocal() as session:
            if args.reset:
                clear_existing_raw_data(session)

            session.add_all(healthkit_models)
            session.add_all(screentime_models)
            session.commit()
    except SQLAlchemyError as exc:
        logger.error("Database ingestion failed: %s", exc)
        return 1

    inserted_url_visits = sum(len(session.url_visits) for session in screentime_models)

    print("Ingestion complete.")
    print(f"- raw_healthkit_events inserted: {len(healthkit_models)}")
    print(f"- raw_healthkit_events skipped: {skipped_healthkit}")
    print(f"- raw_screentime_sessions inserted: {len(screentime_models)}")
    print(f"- raw_screentime_sessions skipped: {skipped_sessions}")
    print(f"- raw_screentime_url_visits inserted: {inserted_url_visits}")
    print(f"- raw_screentime_url_visits skipped: {skipped_url_visits}")

    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Load raw HealthKit and Screen Time data.")
    parser.add_argument(
        "--healthkit-path",
        type=Path,
        default=None,
        help="Optional path to the HealthKit JSON file.",
    )
    parser.add_argument(
        "--screentime-path",
        type=Path,
        default=None,
        help="Optional path to the Screen Time JSON file.",
    )
    parser.add_argument(
        "--profile",
        action="store_true",
        help="Print simple profiling summaries before insertion.",
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Clear existing raw tables before inserting new records.",
    )
    return parser.parse_args()


def configure_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")


def resolve_data_path(path: Path | None, filename: str) -> Path:
    if path is not None:
        return path

    preferred = PROJECT_ROOT / "data" / filename
    if preferred.exists():
        return preferred

    fallback = PROJECT_ROOT / filename
    if fallback.exists():
        logger.info("Using fallback data file outside data/: %s", fallback)
        return fallback

    raise FileNotFoundError(f"Could not find {filename} in data/ or project root.")


def clear_existing_raw_data(session) -> None:
    logger.info("Clearing existing raw tables for local rerun.")
    session.execute(delete(RawScreenTimeUrlVisit))
    session.execute(delete(RawScreenTimeSession))
    session.execute(delete(RawHealthKitEvent))
    session.commit()


if __name__ == "__main__":
    raise SystemExit(main())
