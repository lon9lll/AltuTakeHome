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
from app.scoring.valence_score import compute_valence_scores

logger = logging.getLogger(__name__)


def main() -> int:
    args = parse_args()
    configure_logging()

    try:
        with SessionLocal() as session:
            summary = compute_valence_scores(session, reset=args.reset)
    except SQLAlchemyError as exc:
        logger.error("Valence score computation failed: %s", exc)
        return 1

    print("Valence score computation complete.")
    print(f"- daily_valence_scores inserted: {summary['inserted_count']}")
    print("- example rows:")

    example_rows = summary["example_rows"]
    if not example_rows:
        print("  (no score rows inserted)")
        return 0

    for row in example_rows:
        print(
            "  - "
            f"date={row.date}, "
            f"valence_score={row.valence_score}, "
            f"weighted_sum={row.weighted_sum}, "
            f"baseline_days_used={row.baseline_days_used}"
        )

    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Compute daily Valence Scores from body and digital metrics."
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Clear existing daily_valence_scores before recomputing.",
    )
    return parser.parse_args()


def configure_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")


if __name__ == "__main__":
    raise SystemExit(main())
