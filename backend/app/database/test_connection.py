from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from .db import DATABASE_URL, SessionLocal


def test_connection() -> None:
    """Run a minimal connectivity check against the configured database."""
    try:
        with SessionLocal() as session:
            session.execute(text("SELECT 1"))
        print(f"Database connection successful: {DATABASE_URL}")
    except SQLAlchemyError as exc:
        print(f"Database connection failed for {DATABASE_URL}: {exc}")


if __name__ == "__main__":
    test_connection()
