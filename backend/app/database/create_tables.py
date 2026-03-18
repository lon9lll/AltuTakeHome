from .init_db import init_db


def create_tables() -> None:
    """Create all application tables for local development."""
    init_db()
    print("Database tables created successfully.")


if __name__ == "__main__":
    create_tables()
