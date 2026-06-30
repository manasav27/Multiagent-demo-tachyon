"""Idempotently initialize and seed the conference booking SQLite database."""

from conference_booking_assistant.config.settings import get_settings
from conference_booking_assistant.database.repository import initialize_database


def main() -> None:
    settings = get_settings()
    initialize_database()
    target = (
        settings.database_path
        if settings.database_backend == "sqlite"
        else settings.mysql_database
    )
    print(f"{settings.database_backend} database initialized: {target}")


if __name__ == "__main__":
    main()
