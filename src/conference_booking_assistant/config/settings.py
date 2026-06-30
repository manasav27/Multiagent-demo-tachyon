"""Environment-only application settings."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(PROJECT_ROOT / ".env")


@dataclass(frozen=True, slots=True)
class Settings:
    """Runtime configuration sourced exclusively from environment variables."""

    agent_model: str
    database_backend: str
    database_path: Path
    mysql_database: str | None
    mysql_user: str | None
    mysql_password: str | None
    cloud_sql_connection_name: str | None
    timezone_name: str
    gcp_project_id: str | None
    gcp_location: str

    @property
    def timezone(self) -> ZoneInfo:
        return ZoneInfo(self.timezone_name)


def get_settings() -> Settings:
    database_backend = os.getenv("DATABASE_BACKEND", "sqlite").strip().casefold()
    database_value = os.getenv("DATABASE_PATH", "data/conference_booking.db")
    database_path = Path(database_value)
    if not database_path.is_absolute():
        database_path = PROJECT_ROOT / database_path
    return Settings(
        agent_model=os.getenv("AGENT_MODEL", "gemini-2.5-flash"),
        database_backend=database_backend,
        database_path=database_path,
        mysql_database=os.getenv("MYSQL_DATABASE"),
        mysql_user=os.getenv("MYSQL_USER"),
        mysql_password=os.getenv("MYSQL_PASSWORD"),
        cloud_sql_connection_name=os.getenv("CLOUD_SQL_CONNECTION_NAME"),
        timezone_name=os.getenv("APP_TIMEZONE", "Asia/Kolkata"),
        gcp_project_id=os.getenv("GOOGLE_CLOUD_PROJECT"),
        gcp_location=os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1"),
    )
