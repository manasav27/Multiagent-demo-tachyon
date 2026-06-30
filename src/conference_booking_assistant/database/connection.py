"""Database connection factory for local SQLite and Cloud SQL MySQL."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from ..config.settings import get_settings


def _translate_mysql_sql(sql: str) -> str:
    return (
        sql.replace("BEGIN IMMEDIATE", "START TRANSACTION")
        .replace(" COLLATE NOCASE", "")
        .replace("?", "%s")
    )


class MySqlConnection:
    """Small adapter that exposes the sqlite-style API used by the repository."""

    def __init__(self) -> None:
        settings = get_settings()
        missing = [
            name
            for name, value in (
                ("CLOUD_SQL_CONNECTION_NAME", settings.cloud_sql_connection_name),
                ("MYSQL_DATABASE", settings.mysql_database),
                ("MYSQL_USER", settings.mysql_user),
                ("MYSQL_PASSWORD", settings.mysql_password),
            )
            if not value
        ]
        if missing:
            raise RuntimeError(f"Missing MySQL setting(s): {', '.join(missing)}")

        import pymysql
        from google.cloud.sql.connector import Connector

        self._connector = Connector()
        self._connection = self._connector.connect(
            settings.cloud_sql_connection_name,
            "pymysql",
            user=settings.mysql_user,
            password=settings.mysql_password,
            db=settings.mysql_database,
            cursorclass=pymysql.cursors.DictCursor,
        )

    def __enter__(self) -> MySqlConnection:
        return self

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> None:
        self.close()

    def execute(self, sql: str, parameters: Any = ()) -> Any:
        cursor = self._connection.cursor()
        cursor.execute(_translate_mysql_sql(sql), parameters)
        return cursor

    def executescript(self, script: str) -> None:
        for statement in script.split(";"):
            if statement.strip():
                self.execute(statement)
        self.commit()

    def commit(self) -> None:
        self._connection.commit()

    def rollback(self) -> None:
        self._connection.rollback()

    def close(self) -> None:
        self._connection.close()
        self._connector.close()


def _connect_sqlite(database_path: Path | str | None = None) -> sqlite3.Connection:
    path = Path(database_path) if database_path else get_settings().database_path
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 10000")
    return connection


def connect(database_path: Path | str | None = None) -> sqlite3.Connection | MySqlConnection:
    """Open the configured database backend.

    Passing database_path always uses SQLite, which keeps the existing local tests isolated
    even when .env is configured for Cloud SQL deployment.
    """
    settings = get_settings()
    if database_path is not None or settings.database_backend == "sqlite":
        return _connect_sqlite(database_path)
    if settings.database_backend == "mysql":
        return MySqlConnection()
    raise RuntimeError(f"Unsupported DATABASE_BACKEND: {settings.database_backend}")
