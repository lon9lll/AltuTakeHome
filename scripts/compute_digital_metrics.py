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
from app.metrics.digital_metrics import compute_digital_metrics

logger = logging.getLogger(__name__)


def main() -> int:
    args = parse_args()
    configure_logging()

    try:
        with SessionLocal() as session:
            summary = compute_digital_metrics(
                session,
                reset=args.reset,
                timezone_name=args.timezone,
            )
    except SQLAlchemyError as exc:
        logger.error("Digital metric computation failed: %s", exc)
        return 1

    print("Digital metric computation complete.")
    print(f"- timezone used: {summary['timezone_name']}")
    print(f"- daily_digital_metrics inserted: {summary['inserted_digital_rows']}")
    print(
        f"- daily_social_media_breakdown inserted: "
        f"{summary['inserted_breakdown_rows']}"
    )
    print(f"- normalized_app_usage_events skipped: {summary['skipped_usage_events']}")
    print("- example daily rows:")

    example_digital_rows = summary["example_digital_rows"]
    if not example_digital_rows:
        print("  (no daily rows inserted)")
    else:
        for row in example_digital_rows:
            print(
                "  - "
                f"date={row.date}, "
                f"wake_to_first_screen_minutes={row.wake_to_first_screen_minutes}, "
                f"mid_sleep_phone_use_minutes={row.mid_sleep_phone_use_minutes}, "
                f"doomscroll_sessions={row.doomscroll_sessions}, "
                f"social_media_minutes_total={row.social_media_minutes_total}"
            )

    print("- example social breakdown rows:")
    example_breakdown_rows = summary["example_breakdown_rows"]
    if not example_breakdown_rows:
        print("  (no social breakdown rows inserted)")
    else:
        for row in example_breakdown_rows:
            print(
                "  - "
                f"date={row.date}, "
                f"app_name={row.app_name}, "
                f"minutes_used={row.minutes_used}"
            )

    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Compute daily digital metrics from normalized app usage."
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Clear existing daily_digital_metrics and daily_social_media_breakdown first.",
    )
    parser.add_argument(
        "--timezone",
        default=None,
        help="Optional IANA timezone name used for local-day grouping.",
    )
    return parser.parse_args()


def configure_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")


if __name__ == "__main__":
    raise SystemExit(main())
