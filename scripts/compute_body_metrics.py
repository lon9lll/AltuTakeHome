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
from app.metrics.body_metrics import compute_body_metrics

logger = logging.getLogger(__name__)


def main() -> int:
    args = parse_args()
    configure_logging()

    try:
        with SessionLocal() as session:
            summary = compute_body_metrics(session, reset=args.reset)
    except SQLAlchemyError as exc:
        logger.error("Body metric computation failed: %s", exc)
        return 1

    print("Body metric computation complete.")
    print(f"- daily_body_metrics inserted: {summary['inserted_count']}")
    print("- example rows:")

    example_rows = summary["example_rows"]
    if not example_rows:
        print("  (no rows inserted)")
        return 0

    for row in example_rows:
        print(
            "  - "
            f"date={row.date}, "
            f"sleep_start_time={row.sleep_start_time}, "
            f"sleep_end_time={row.sleep_end_time}, "
            f"sleep_duration_minutes={row.sleep_duration_minutes}, "
            f"step_count={row.step_count}, "
            f"active_energy_kcal={row.active_energy_kcal}, "
            f"exercise_minutes={row.exercise_minutes}, "
            f"resting_heart_rate={row.resting_heart_rate}"
        )

    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Compute daily body metrics from raw HealthKit data.")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Clear existing daily_body_metrics before recomputing.",
    )
    return parser.parse_args()


def configure_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")


if __name__ == "__main__":
    raise SystemExit(main())
