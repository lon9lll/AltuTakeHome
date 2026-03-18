from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_ROOT = PROJECT_ROOT / "backend"

if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from sqlalchemy.exc import SQLAlchemyError

from app.database.db import SessionLocal
from app.services.normalization import normalize_screentime_usage

logger = logging.getLogger(__name__)


def main() -> int:
    args = parse_args()
    configure_logging()

    try:
        with SessionLocal() as session:
            summary = normalize_screentime_usage(session, reset=args.reset)
    except SQLAlchemyError as exc:
        logger.error("Normalization failed: %s", exc)
        return 1

    print("Normalization complete.")
    print(f"- normalized_app_usage_events inserted: {summary['inserted_total']}")
    print(f"- raw_screentime_sessions skipped: {summary['skipped_sessions']}")
    print(f"- raw_screentime_url_visits skipped: {summary['skipped_url_visits']}")
    print("- inserted counts by source_type and app_name:")

    counts = summary["counts_by_source_type_and_app_name"]
    if not counts:
        print("  (no normalized rows inserted)")
        return 0

    for (source_type, app_name), count in counts.items():
        print(f"  - {source_type} | {app_name}: {count}")

    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Normalize Screen Time usage into unified app events.")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Clear existing normalized_app_usage_events before rerun.",
    )
    return parser.parse_args()


def configure_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")


if __name__ == "__main__":
    raise SystemExit(main())
